
'''
Adapted by Zack Geballe, 2021, starting from github picotech.picosdk-python-wrappers

Functions to operate Picoscope oscilloscopes.

# Copyright (C) 2018 Pico Technology Ltd. See LICENSE file for terms.
#
# PS4824 BLOCK MODE EXAMPLE
# This example opens a 4000a driver device, sets up two channels and a trigger then collects a block of data.
# This data is then plotted as mV against time in ns.
           
'''

import ctypes
import numpy as np
import copy
import time
from scipy import signal #.signal import savgol_filter, resample, butter
import json
from matplotlib.ticker import (MultipleLocator, FormatStrFormatter,
                               AutoMinorLocator)


import picosdk
from picosdk.ps4000a import ps4000a 
from picosdk.ps5000a import ps5000a 
import matplotlib.pyplot as plt
from picosdk.functions import adc2mV, mV2adc, assert_pico_ok

from _process_PMT_functions import Planck, loadPicoScopeDataJSON
from _process_functions_general import filter_timeseries



def open_PicoScopes(ee):
    all_picoscopes = []
    if ee.oscilloscopes.PMTBoolean_Left_Right_SecondRight[0]:
        all_picoscopes.append(picoscope_data(ctypes.create_string_buffer(b'IO714/0167'),scopeName = 'LeftPMT',softwareNumber=4000))
    if ee.oscilloscopes.PMTBoolean_Left_Right_SecondRight[1]:
        all_picoscopes.append(picoscope_data(ctypes.create_string_buffer(b'IW009/0135'),scopeName = 'RightPMT',softwareNumber=4000))
    if ee.oscilloscopes.PMTBoolean_Left_Right_SecondRight[2]:
        all_picoscopes.append(picoscope_data(ctypes.create_string_buffer(b'JO279/0021'),scopeName = 'SecondRightPMT',softwareNumber=4000))
    all_picoscopes.append(picoscope_data(ctypes.create_string_buffer(b'IW009/0070'),scopeName = 'Electrical',softwareNumber=5000))
    
    for i in np.r_[0:len(all_picoscopes)]:
        picoscope = all_picoscopes[i]
        chandle2 = ctypes.c_int16()
        status = {}
        
        if picoscope.softwareNumber==4000:
            # Open 4000 series PicoScope
            # Returns handle to chandle for use in future API functions
            status["openunit"] = ps4000a.ps4000aOpenUnit(ctypes.byref(chandle2), picoscope.serialNumber)
            all_picoscopes[i].chandle = chandle2
        else:
            status["openunit"] = ps5000a.ps5000aOpenUnit(ctypes.byref(picoscope.chandle), None, 1)
            status["setResolution"] = ps5000a.ps5000aSetDeviceResolution(picoscope.chandle,1) #8,12,14,15,16 bit are 0,1,2,3,4
        
        try:
            assert_pico_ok(status["openunit"])
        except:
        
            powerStatus = status["openunit"]
        
            if powerStatus == 286:
                if softwareNumbers[i]==4000:
                    status["changePowerSource"] = ps4000a.ps4000aChangePowerSource(picoscope.chandle, powerStatus)
                else:
                    status["changePowerSource"] = ps5000a.ps5000aChangePowerSource(picoscope.chandle, powerStatus)                    
            else:
                raise
            assert_pico_ok(status["changePowerSource"])
    return(all_picoscopes)

class channel_4824:
    def __init__(self, channel = 'A',coupling = 'DC', V_range=1,analog_offset = 0):
        self.channel = channel
        channel_list = ['A','B','C','D','E','F','G','H']
        self.channel_int = np.where(np.array(channel_list)==channel)[0][0]
        range_list = [10e-3, 20e-3, 50e-3, 
                100e-3, 200e-3, 500e-3,
                1, 2, 5,
                10, 20, 50,
                100, 200]
        self.V_range_int = np.argmin(np.abs(np.array(range_list)-V_range))
        self.V_range = range_list[self.V_range_int]
        coupling_list = ['huh','DC','huh']
        self.coupling_int = np.where(np.array(coupling_list)==coupling)[0][0]
        self.analog_offset = analog_offset

class channel_5444:
    def __init__(self, channel = 'A',coupling = 'DC', V_range=1,analog_offset = 0):
        self.channel = channel
        channel_list = ['A','B','C','D','EXT']
        self.channel_int = np.where(np.array(channel_list)==channel)[0][0]
        if channel == 'EXT':
            V_range = 5 #And maxADC = 32767, which is same as maxADC for ChA-D if using 12,14,15, or 16-bit
        range_list = [
                10e-3,   20e-3,  50e-3, 
                100e-3, 200e-3, 500e-3,
                1, 2, 5,
                10, 20, 50]
        self.V_range_int = np.argmin(np.abs(np.array(range_list)-V_range))
        self.V_range = range_list[self.V_range_int]
        coupling_list = ['huh', 'DC', 'huh']
        self.coupling_int = np.where(np.array(coupling_list)==coupling)[0][0]
        self.analog_offset = analog_offset        
#        ps.PS5000A_CHANNEL["PS5000A_CHANNEL_A"]

class trigger_40005000:
    def __init__(self,Ch,threshold, direction='rising',delay = -0e-6,
                 maxADC = ctypes.c_int16(32767)):
        self.source = Ch.channel
        self.source_int = Ch.channel_int
        self.threshold = threshold #V
        self.threshold_int = mV2adc(threshold*1e3, Ch.V_range_int, maxADC)
       # print('threshold_int',self.threshold_int)
        direction_list = ['above','below','rising','falling']
        self.direction = direction
        self.direction_int = np.where(np.array(direction_list)==direction)[0][0]
        # Delay notes: posivite int is a negative delay. How to get positive delay?
        if delay < 0:
            self.delay_int = int(-delay/(timeIntervalns.value*1e-9))
        else:
            self.delay_int = 0
            
class picoscope_data:
    def __init__(self, serialNumber,scopeName = 'RightPMT',
                softwareNumber=4000,chandle=ctypes.c_int16(),
                 timeIntervalns=[], nCh=0, n_bt=0, n_at=0, channels=[], 
                 i4trigger=[], trigger=[], maxADC=0,
                 nReps = 1,  nHeatingReps = 1,
                 sourceWavelength=[],
                 ActonCentralWavelengths=[],
                 SpectrometerMotorPositions=[]):
        self.scopeName = scopeName
        self.serialNumber = serialNumber
        self.softwareNumber = softwareNumber
        self.chandle = chandle
        self.timeIntervalns = timeIntervalns
        self.nCh = nCh #number of channels
        self.n_bt = n_bt #number of samples before trigger
        self.n_at = n_at #number of samples after trigger
        self.channels = channels 
        self.i4trigger = i4trigger
        self.trigger = trigger
        self.maxADC = maxADC
        self.nReps  = nReps 
        self.VtimeAvg = np.zeros((nCh,nHeatingReps))
        self.VrepAvg = np.zeros((nCh, n_bt + n_at)) 
        self.VrepStd = np.zeros((nCh, n_bt + n_at))
        self.sourceWavelength = sourceWavelength
        self.ActonCentralWavelengths = ActonCentralWavelengths
        self.SpectrometerMotorPositions = SpectrometerMotorPositions
        # self.saveAllV_Boolean = saveAllV_Boolean
        # if saveAllV_Boolean:
        #     self.all_V = np.zeros((nCh,n_bt+n_at,nReps4scope))
        # else:
        #     self.all_V = []


def savePicoScope(picoscope,ss):
    data = {}
    data['scopeSerialNumber'] = str(picoscope.serialNumber.value)[2:-1]
    data['softwareNumber'] = picoscope.softwareNumber
    data['scopeName'] = picoscope.scopeName
    data['timeIntervalns'] = picoscope.timeIntervalns.value
    data['nCh'] = picoscope.nCh
    data['n_bt'] = picoscope.n_bt
    data['n_at'] = picoscope.n_at
    channels = []
    channel_ints = []
    V_ranges = []
    V_range_ints = []
    analog_offsets = []
    coupling_ints = []
    for Ch in picoscope.channels:
        channels.append(Ch.channel)
        channel_ints.append(float(Ch.channel_int))
        V_ranges.append(Ch.V_range)
        V_range_ints.append(float(Ch.V_range_int))
        analog_offsets.append(Ch.analog_offset)
        coupling_ints.append(float(Ch.coupling_int))
    data['channels'] = channels
    data['channel_ints'] = channel_ints
    data['V_ranges'] = V_ranges
    data['V_range_ints'] = V_range_ints
    data['analog_offsets'] = analog_offsets
    data['coupling_ints'] = coupling_ints
    data['i4trigger'] = picoscope.i4trigger
    data['maxADC'] = picoscope.maxADC.value
    data['nReps4scope'] = picoscope.nReps
    data['nHeatingReps'] = ss.experiment.PulseGen.nHeatingReps
    data['VrepAvg'] = np.ndarray.tolist(picoscope.VrepAvg)
    data['VrepStd'] = np.ndarray.tolist(picoscope.VrepStd)
    data['Vavg_before_pulse'] = np.ndarray.tolist(np.mean(picoscope.VrepAvg[:,:picoscope.n_bt],axis = 1))
    data['VtimeAvg'] = np.ndarray.tolist(picoscope.VtimeAvg)
    data['sourceWavelength'] = picoscope.sourceWavelength
    data['SpectrometerMotorPositions'] = list(picoscope.SpectrometerMotorPositions)
    # Redundant with metadata file
    data['Vbank'] = ss.experiment.PulseAmp.Vbank_read
    data['Vbias_PMT_LeftRight'] = ss.experiment.PMTs.Vbias_PMT_LeftRight
    data['nRepsPerScanPosition'] = ss.experiment.other.nRepsPerScanPosition
    
    # data['set_Vbank_Boolean'] = ss.experiment.PulseAmp.set_Vbank_Boolean
    # data['Vbank_lowV'] = ss.experiment.PulseAmp.Vbank_lowV
    # data['Vbias_PMT_LeftRight'] = ss.experiment.PMTs.Vbias_PMT_LeftRight
    # data['scanBoolean'] = ss.experiment.other.scanBoolean
    # 
    # data['grating_gPerMM'] = ss.experiment.optics_and_lighting.grating_gPerMM
    # data['ActonMotorPosition'] = ss.Acton.centralWavelength
    # data['ThorLabsMotorPosition'] = ss.experiment.optics_and_lighting.ThorLabsMotorPosition
    # data['PMT_relays_Boolean'] = ss.experiment.other.PMT_relays_Boolean
    # data['pulse_duration'] = ss.experiment.PulseGen.pulse_duration
    # data['pulse_frequency'] = ss.experiment.PulseGen.pulse_frequency
    # data['nRepsShutterClosed'] = ss.experiment.optics_and_lighting.nRepsShutterClosed
    # data['heatWithShutterClosedBoolean'] = ss.experiment.optics_and_lighting.heatWithShutterClosedBoolean
    # data['attenuation_Iprobe_dB'] = ss.experiment.oscilloscopes.attenuation_Iprobe_dB 
    # data['extra_Rbuffer'] = ss.experiment.PulseAmp.extra_Rbuffer
    # data['PulseAmp_name'] = ss.experiment.PulseAmp.PulseAmp_name
    # data['objective_lens'] = ss.experiment.optics_and_lighting.objective_lens
    # data['focusing_lens'] = ss.experiment.optics_and_lighting.focusing_lens 
    # data['aperture_diameter']  = ss.experiment.optics_and_lighting.aperture_diameter
    # data['PearsonProbeModelNumber'] = ss.experiment.PulseAmp.PearsonProbeModelNumber
    ## Photo information
    folder = ss.file.folder
    name = '%s_%s.json' %(ss.file.fnameRaw, picoscope.scopeName)
    with open(folder+name, 'w') as write_file:
        json.dump(data, write_file)
    print('Saved',name)
    return()


def setup_PicoScopes(all_picoscopes, ee):
    for i in np.r_[0:len(all_picoscopes)]:
        if all_picoscopes[i].softwareNumber==4000:
            all_picoscopes[i] = setup_PicoScope4000(all_picoscopes[i],ee)
        else:
            all_picoscopes[i] = setup_PicoScope5000(all_picoscopes[i],ee)
    return(all_picoscopes)
        
def setup_PicoScope5000(picoscope,ee):
    status = {}
    # Finds the max ADC count
    maxADC = ctypes.c_int16()
    status["maximumValue"] = ps5000a.ps5000aMaximumValue(picoscope.chandle, ctypes.byref(maxADC))
    status["resolution"] = ps5000a.ps5000aSetDeviceResolution(picoscope.chandle, 12)
    if ee.oscilloscopes.nReps4scope >4000:
        status["close"] = ps5000a.ps5000aCloseUnit(picoscope.chandle)
        assert_pico_ok(status["close"])
        raise Exception('Code not tested for nReps4scope > 4,000')   
    i4trigger = -1
    Vranges = ee.oscilloscopes.VrangesElectrical
    channels = [
           channel_5444('A','DC',Vranges[0],0),
           channel_5444('B','DC',Vranges[1],0),
          channel_5444('C','DC',Vranges[2],0),
          channel_5444('EXT','DC',5.0,0)
          ]
    nCh = len(channels)
    for i in np.r_[0:nCh]:
        if channels[i].channel != 'EXT':
            status["setCh"+str(i)] = ps5000a.ps5000aSetChannel(picoscope.chandle, channels[i].channel_int, 1, 
                                  channels[i].coupling_int, channels[i].V_range_int, 0)
            assert_pico_ok(status["setCh"+str(i)])
    drive_frequency = 10 #Hz
    t2use = np.max((2/drive_frequency, 5)) #s
    # Set oscilloscope timeout to max(2x drive period, 100 ms)
    timeout_ms = ctypes.c_int16(int(t2use*2000))
   # timeout_ms = ctypes.c_int16(int(1e4))
    # Set number of pre and post trigger samples to be collected
    n_bt = int(0.3*ee.oscilloscopes.nTimePoints)
    n_at = int(0.7*ee.oscilloscopes.nTimePoints)
    maxSamples = n_bt + n_at  
    # Here we assume 12-bit mode
    desiredSamplingInterval = ee.oscilloscopes.scopeMaxTime/n_at
#    timebase = int(max(3,  np.log2(desiredSamplingInterval*500e6)+1)))   
#   WARNING: Approximate. See section 3.6 of picoscope-5000-manual for details.
    timebase = int(max(3, np.ceil(desiredSamplingInterval*62.5e6+3)))#,np.ceil(np.log2(desiredSamplingInterval*500e6)+1)))   
  #  print('timebase',timebase)
    ee.oscilloscopes.scopeMaxTime5000Actual = (timebase-3)/62.5e6*n_at
    ee.oscilloscopes.nTimePoints = maxSamples
    
    # Get timebase information
    timeIntervalns = ctypes.c_float()
    returnedMaxSamples = ctypes.c_int32()
    oversample = ctypes.c_int16(1)
    status["getTimebase2"] = ps5000a.ps5000aGetTimebase2(picoscope.chandle, timebase, maxSamples, ctypes.byref(timeIntervalns), ctypes.byref(returnedMaxSamples), 0)
    assert_pico_ok(status["getTimebase2"])
    
    trigger = trigger_40005000(Ch=channels[i4trigger],threshold=1,direction='rising',maxADC = maxADC)
    status["trigger"] = ps5000a.ps5000aSetSimpleTrigger(picoscope.chandle, 1, trigger.source_int, trigger.threshold_int, 
                                                    trigger.direction_int, trigger.delay_int, timeout_ms)
    
    assert_pico_ok(status["trigger"])
    ps5000a.ps5000aSetNoOfCaptures(picoscope.chandle, ee.oscilloscopes.nReps4scope)
    # Set number of memory segments
    noOfCaptures = ee.oscilloscopes.nReps4scope
    maxSegments = ctypes.c_uint64(noOfCaptures*2)
    status["memorySegments"] = ps5000a.ps5000aMemorySegments(picoscope.chandle, noOfCaptures,
                                                  ctypes.byref(maxSegments))
    assert_pico_ok(status["memorySegments"])
  
    # Set number of captures
    status["setNoOfCaptures"] = ps5000a.ps5000aSetNoOfCaptures(picoscope.chandle, noOfCaptures)
    assert_pico_ok(status["setNoOfCaptures"])
  
    # Run block capture
    # create converted type maxSamples
    cmaxSamples = ctypes.c_int32(maxSamples)
    timeIndisposedMs = ctypes.c_double(0)
    status["runBlock"] = ps5000a.ps5000aRunBlock(picoscope.chandle, n_bt, n_at, timebase, 
                  ctypes.byref(timeIndisposedMs), 0, None, None)
    assert_pico_ok(status["runBlock"])
  
    # display status returns
    #print(status)
  
    picoscope = picoscope_data(picoscope.serialNumber,picoscope.scopeName,picoscope.softwareNumber,picoscope.chandle,
                                timeIntervalns, nCh, n_bt, n_at, channels,
                     i4trigger, trigger, maxADC, nReps = ee.oscilloscopes.nReps4scope, nHeatingReps = ee.PulseGen.nHeatingReps)
    return(picoscope)

def setup_PicoScope4000(picoscope,ee):
      status = {}
      
      i4trigger = -1
      if ee.oscilloscopes.nReps4scope > 6000:
          status["close"] = ps4000a.ps4000aCloseUnit(picoscope.chandle)
          assert_pico_ok(status["close"])
          raise Exception('Code not tested for nReps4scope > 4,000')    
    
      # Set up channels A-H
      # handle = picoscope.chandle
      # enabled = 1
      # analogOffset = 0 V
      if picoscope.scopeName == 'LeftPMT':
          Vranges = ee.oscilloscopes.VrangesPMT_Left_Right_SecondRight[0]
      elif picoscope.scopeName == 'RightPMT':
          Vranges = ee.oscilloscopes.VrangesPMT_Left_Right_SecondRight[1]
      elif picoscope.scopeName == 'SecondRightPMT':
          Vranges = ee.oscilloscopes.VrangesPMT_Left_Right_SecondRight[2]
      else:
          raise Exception('PicoScope4000 scopeName not recognized.')
      channels = [
          channel_4824('A','DC',Vranges[0],0),
          channel_4824('B','DC',Vranges[1],0),
          channel_4824('C','DC',Vranges[2],0),
          channel_4824('D','DC',Vranges[3],0),
          channel_4824('E','DC',Vranges[4],0),
          channel_4824('F','DC',Vranges[5],0),
          channel_4824('G','DC',Vranges[6],0),
          channel_4824('H','DC',5.0,0)
          ]
      
      nCh =  len(channels)
      for i in np.r_[0:nCh]:
          status["setCh"+str(i)] = ps4000a.ps4000aSetChannel(picoscope.chandle, channels[i].channel_int, 1, 
                                  channels[i].coupling_int, channels[i].V_range_int, 0)
          assert_pico_ok(status["setCh"+str(i)])
      
      drive_frequency = 10 #Hz
      t2use = np.max((2/drive_frequency, 5)) #s
      # Set oscilloscope timeout to max(2x drive period, 100 ms)
      timeout_ms = ctypes.c_int16(int(t2use*2000))
   #   timeout_ms = ctypes.c_int16(int(1e4))
      # Set number of pre and post trigger samples to be collected
      n_bt = int(0.3*ee.oscilloscopes.nTimePoints)
      n_at = int(0.7*ee.oscilloscopes.nTimePoints)
      maxSamples = n_bt + n_at    
      desiredSamplingInterval = ee.oscilloscopes.scopeMaxTime/n_at
      timebase = int(max(1, np.ceil(desiredSamplingInterval/12.5e-9 - 1))) # timebase 1, 40 MS/s max if > 4 Ch enabled; timebase 0, 80 MS/s up to 4 Ch enabled 
      
      # Get timebase information
      timeIntervalns = ctypes.c_float()
      returnedMaxSamples = ctypes.c_int32()
      oversample = ctypes.c_int16(1)
      # status["getTimebase2"] = ps4000a.ps4000aGetTimebase2(picoscope.chandle, timebase, maxSamples, 
      #                       ctypes.byref(timeIntervalns), ctypes.byref(returnedMaxSamples), 0)
      # assert_pico_ok(status["getTimebase2"])
      
      status["getTimebase2"] = ps4000a.ps4000aGetTimebase2(picoscope.chandle, timebase, maxSamples, ctypes.byref(timeIntervalns), ctypes.byref(returnedMaxSamples), 0)
      assert_pico_ok(status["getTimebase2"])
      
      maxADC = ctypes.c_int16(32767)
      ee.oscilloscopes.scopeMaxTime4000Actual = timebase*12.5e-9*n_at
      ee.oscilloscopes.nTimePoints = maxSamples
      trigger = trigger_40005000(Ch=channels[i4trigger],threshold=1,direction='rising',maxADC = maxADC)
      # Set up single trigger
      # handle = picoscope.chandle
      # enabled = 1
      # auto Trigger = 1000 ms; 0 for waiting indefinitely
      status["trigger"] = ps4000a.ps4000aSetSimpleTrigger(picoscope.chandle, 1, trigger.source_int, trigger.threshold_int, 
                                                     trigger.direction_int, trigger.delay_int, timeout_ms)
      assert_pico_ok(status["trigger"])
      #status["resetTrigger"] = ps4000a.ps4000aSetTriggerChannelProperties()
      #ps4000a.ps4000aSetTriggerChannelDirections(picoscope.chandle,[2],1)
     
      #ps4000aNearestSampleIntervalStateless() 
      ps4000a.ps4000aSetNoOfCaptures(picoscope.chandle, ee.oscilloscopes.nReps4scope)
      
      # Set number of memory segments
      noOfCaptures = ee.oscilloscopes.nReps4scope
      maxSegments = ctypes.c_uint64(noOfCaptures*2)
      status["memorySegments"] = ps4000a.ps4000aMemorySegments(picoscope.chandle, noOfCaptures,
                                                          ctypes.byref(maxSegments))
      assert_pico_ok(status["memorySegments"])
      
      # Set number of captures
      status["setNoOfCaptures"] = ps4000a.ps4000aSetNoOfCaptures(picoscope.chandle, noOfCaptures)
      assert_pico_ok(status["setNoOfCaptures"])
      
      # Run block capture
      # create converted type maxSamples
      cmaxSamples = ctypes.c_int32(maxSamples)
      timeIndisposedMs = ctypes.c_double(0)
      status["runBlock"] = ps4000a.ps4000aRunBlock(picoscope.chandle, n_bt, n_at, timebase, 
                          ctypes.byref(timeIndisposedMs), 0, None, None)
      assert_pico_ok(status["runBlock"])
      
    # display status returns
      #print(status)
      
      picoscope = picoscope_data(picoscope.serialNumber,picoscope.scopeName,picoscope.softwareNumber,picoscope.chandle,
                                timeIntervalns, nCh, n_bt, n_at, channels,
                     i4trigger, trigger, maxADC,nReps = ee.oscilloscopes.nReps4scope,  nHeatingReps = ee.PulseGen.nHeatingReps)
      return(picoscope)

def collect_PicoScopes(all_picoscopes, ss, n2announce=1,print_comments = False):
    for i in np.r_[0:len(all_picoscopes)]:
        all_picoscopes[i] = collectOnePicoScope(all_picoscopes[i],ss,n2announce,print_comments)
    return(all_picoscopes)

def collectOnePicoScope(picoscope, ss, n2announce = 1, print_comments = False):
    interval2announce = int(picoscope.nReps/n2announce)
    maxSamples = picoscope.n_bt+picoscope.n_at
    # create converted type maxSamples
    cmaxSamples = ctypes.c_int32(maxSamples)
    
    status = {}
    
    ################ Wait for all n_rep triggers #####################
    ready = ctypes.c_uint32(0)
    check = ctypes.c_uint32(picoscope.nReps)
  #  overflow = ctypes.c_int16()
    # Creates a overlow location for data
    overflow = (ctypes.c_int16 * picoscope.nReps)()   

    previous_value = 0
    while ready.value != check.value:
        if picoscope.softwareNumber == 4000:
            status["NoOfCapture"] = ps4000a.ps4000aGetNoOfCaptures(picoscope.chandle, ctypes.byref(ready))
        else:
            status["NoOfCapture"] = ps5000a.ps5000aGetNoOfCaptures(picoscope.chandle, ctypes.byref(ready))
        if n2announce > 0:
            fraction_of_progress = ready.value/interval2announce
            if previous_value != ready.value:
                if int(fraction_of_progress) == fraction_of_progress and print_comments:
                    print('Waiting for trigger ', ready.value, 'of', picoscope.nReps)
                previous_value = ready.value
    
    if picoscope.nReps > 10:
        t2sleep = 3/10
    else:
        t2sleep = 0.1/10
    if n2announce > 0 and print_comments:
        print('Sleeping for ',t2sleep,'s'); time.sleep(t2sleep) #Need sleep > 1 second when nReps4scope = 20
      
    ######################################################################
    ########################## Upload data and close scope ##############################
    if picoscope.nReps > 500:
        t2sleep4upload = 0.01/10 #0.05 is too short on Oct 13,0.01 is okay on Oct 14-15
    else:            
        t2sleep4upload = 0.01/10
    if n2announce > 0 and print_comments:
        a = round(t2sleep4upload*interval2announce ,1)
        b = int(interval2announce )
        print('Uploading from %s scope with %s s sleep per interval of %s reps' % (picoscope.scopeName, a,b))
    j_previous = 0; previous_time = time.perf_counter()
    
    for j in range(picoscope.nReps):
        for i in range(picoscope.nCh):
            if picoscope.channels[i].channel != 'EXT':
                globals()['bufferCh%sSegment%s' % (i,j) ] = (ctypes.c_int16 * maxSamples)()
            
                # Setting the data buffer location for data collection from channel A
                # Handle = Chandle
                #globals()['source%s' % i] = ps4000a.PS4000A_CHANNEL["PS4000A_CHANNEL_H"]
                # Buffer max = ctypes.byref(bufferAMax)
                # Buffer min = ctypes.byref(bufferAMin)
                # Buffer length = maxsamples
                # Segment index = 0
                # Ratio mode = ps5000a_Ratio_Mode_None = 0
                if picoscope.softwareNumber == 4000:
                    status["SetDataBuffers"] = ps4000a.ps4000aSetDataBuffer(picoscope.chandle, picoscope.channels[i].channel_int, ctypes.byref(globals()['bufferCh%sSegment%s' % (i,j)]), maxSamples, j, 0)
                else:
                    status["SetDataBuffers"] = ps5000a.ps5000aSetDataBuffer(picoscope.chandle, picoscope.channels[i].channel_int, ctypes.byref(globals()['bufferCh%sSegment%s' % (i,j)]), maxSamples, j, 0)
                
                assert_pico_ok(status["SetDataBuffers"])
        
        # Sleep
        time.sleep(t2sleep4upload)
        ## Announce upload
        if n2announce > 0 and print_comments:
            fraction_of_progress = (j+1)/interval2announce 
            if int(fraction_of_progress) == fraction_of_progress:
                new_time =  time.perf_counter()
    #            if fraction_of_progress > 1:
                print('Upload', j_previous+1,'-',j+1, 'of', picoscope.nReps, 'completed in',round(new_time-previous_time,1),'s')
                previous_time = new_time
                j_previous = j+1
     
    # print('Sleeping for ',t2sleep,'s'); time.sleep(t2sleep)
    # print('Getting Values')
    if picoscope.softwareNumber == 4000:
        status["getValues"] = ps4000a.ps4000aGetValuesBulk(picoscope.chandle, ctypes.byref(cmaxSamples), 0, picoscope.nReps-1, 0, 0, ctypes.byref(overflow))
    else:
        status["getValues"] = ps5000a.ps5000aGetValuesBulk(picoscope.chandle, ctypes.byref(cmaxSamples), 0, picoscope.nReps-1, 0, 0, ctypes.byref(overflow))
    
    assert_pico_ok(status["getValues"])

    if 0:
        if picoscope.softwareNumber == 4000:
            # Handle = chandle
            # Times = Times = (ctypes.c_int16*10)() = ctypes.byref(Times)
            # Timeunits = TimeUnits = ctypes.c_char() = ctypes.byref(TimeUnits)
            # Fromsegmentindex = 0
            # Tosegementindex = 9
            # Set number of memory segments
            noOfCaptures = picoscope.nReps
            maxSegments = ctypes.c_uint32(noOfCaptures*2) #FAILS
            maxSegments = -1 #FAILS
            maxSegments = 9 #FAILS
            print('Sleeping for ',t2sleep,'s'); time.sleep(t2sleep)
            print('Getting Trigger times')
            Times = (ctypes.c_int16*10)()
            TimeUnits = ctypes.c_char()
            status["GetValuesTriggerTimeOffsetBulk"] = ps4000a.ps4000aGetValuesTriggerTimeOffsetBulk64(picoscope.chandle, ctypes.byref(Times), ctypes.byref(TimeUnits), 0, 9) #maxSegments
            print('Times',Times)
            for i in range(len(Times)):
                print('i=',i,', Times[i]=',Times[i])
            assert_pico_ok(status["GetValuesTriggerTimeOffsetBulk"])

        # if 0:
        #     # Get and print TriggerInfo for memory segments
        #     # Create array of ps4000a.PS5000A_TRIGGER_INFO for each memory segment
        #     Ten_TriggerInfo = (ps4000a.PS5000A_TRIGGER_INFO*picoscope.nReps) ()
            
        #     status["GetTriggerInfoBulk"] = ps4000a.ps4000aGetTriggerInfoBulk(chandle, ctypes.byref(Ten_TriggerInfo), 0, picoscope.nReps-1)
        #     assert_pico_ok(status["GetTriggerInfoBulk"])
            
        #     print("Printing triggerInfo blocks")
        #     for i in Ten_TriggerInfo:
        #         print("PICO_STATUS is ", i.status)
        #         print("segmentIndex is ", i.segmentIndex)
        #         print("triggerTime is ", i.triggerTime)
        #         print("timeUnits is ", i.timeUnits)
        #         print("timeStampCounter is ", i.timeStampCounter)
    
    
    # print('Sleeping for ',t2sleep,'s'); time.sleep(t2sleep)
    # print('Averaging uploaded data')
            # Create buffers ready for assigning pointers for data collection
    
    pp = ss.experiment.PulseGen
    
    B4 = (ss.experiment.optics_and_lighting.heatWithShutterClosedBoolean) and (picoscope.softwareNumber == 5000)
    
    for i in np.r_[0:picoscope.nCh]:
        if picoscope.channels[i].channel != 'EXT':
            aa = []
            bb = []
            for j in np.r_[0:picoscope.nReps]:
                countsVsTime = globals()['bufferCh%sSegment%s' % (i,j) ] 
                V = 1e-3*np.array(adc2mV(countsVsTime, 
                            picoscope.channels[i].V_range_int, picoscope.maxADC))
                B3 = (j < picoscope.nReps-ss.experiment.optics_and_lighting.nRepsShutterClosed)
                if B3: #Heating on
                    aa.append(V)
                else:
                    if B4 and not(B3): #Throw out electrical data when shutter closed and pulsing
                        V = np.zeros(np.shape(V))
                    bb.append(V)
            picoscope.VtimeAvg[i] = np.mean(aa,axis =1) 
            picoscope.VrepAvg[i] = np.mean(aa,axis=0)
            picoscope.VrepStd[i] = np.std(aa,axis=0)
            if ss.experiment.optics_and_lighting.nRepsShutterClosed>0:
                if i != np.mod(picoscope.i4trigger,picoscope.nCh):
                    picoscope.VtimeAvg[i] -= np.mean(bb)
                    picoscope.VrepAvg[i] -= np.mean(bb,axis=0)
                    picoscope.VrepStd[i] = (picoscope.VrepStd[i]**2  + np.std(bb,axis=0)**2)**0.5
                   # print('Subtracting i=',i)
            #Clear buffer
            for j in np.r_[0:picoscope.nReps]:
                del globals()['bufferCh%sSegment%s' % (i,j) ]
    #         plt.title('Debugging in _PicoScope4PMT')
    #         plt.plot(picoscope.VtimeAvg[i,:])
    # plt.show()
    # if ss.analysis.zeroPicoScopeBoolean:
    #     try:
    #         if print_comments:
    #             print('Subtracting PicoScope zero voltages from today\'s file')
    #             before = copy.copy(picoscope.VtimeAvg[:,0])
    #         picoscope.VtimeAvg = zero_PicoScope_data(picoscope.VtimeAvg,ss,picoscope.scopeName)
    #         picoscope.VrepAvg = zero_PicoScope_data(picoscope.VrepAvg,ss,picoscope.scopeName)
    #         if print_comments:
    #             after = picoscope.VtimeAvg[:,0]
    #             print('Rep. number 1 VtimeAvg value changes by ratio:', np.array(after)/np.array(before))
    #             print('Rep. number 1 VtimeAvg value changes by mV:', np.array(after-before)*1e3)
    #     except:
    #         print('WARNING: failed to subtract picoscope zero voltages. Proceeding with save, plot...')

    
    if picoscope.softwareNumber == 4000:
        status["stop"] = ps4000a.ps4000aStop(picoscope.chandle)
        status["close"] = ps4000a.ps4000aCloseUnit(picoscope.chandle)
    else:
        status["stop"] = ps5000a.ps5000aStop(picoscope.chandle)
        status["close"] = ps5000a.ps5000aCloseUnit(picoscope.chandle)
        
    assert_pico_ok(status["stop"])
    assert_pico_ok(status["close"])
        
    # display status returns
    #print(status)
    if print_comments:
        print('Saving PicoScope data')
    savePicoScope(picoscope,ss)
    
    return(picoscope)

def rainbow4plotting(nColors = 7):
    import matplotlib.cm as color_maker
    from cycler import cycler
    colors = color_maker.rainbow(np.linspace(1,0, nColors))
    #colors = color_maker.hot(np.linspace(0, 0.65, nColors))
    plt.rc('axes', prop_cycle=(cycler(color=colors)))
    colors =np.r_[colors,[[0,0,0,1]]]
    return(colors)

def plot_PicoScopes(all_picoscopes, ss,print_comments=False):
    for i in np.r_[0:len(all_picoscopes)]:
        for BB in [True,False]:
            plotOnePicoScope(all_picoscopes[i],ss,show_Vrange_Boolean=BB,print_comments = print_comments)
    # if ss.experiment.other.PMT_relays_Boolean and ss.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[1] and ss.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[2]:
    #     plotRubySpectrum(all_picoscopes,ss,print_comments = print_comments)
    plt.show()        
    return()

#def plotRubySpectrum(all_picoscopes,ss,print_comments = True):
#     fname = '%s_Right_Spectrum.jpg' % (ss.file.fnameRaw)
#     aaa = [[],[]]
#     for ii in np.r_[0:len(all_picoscopes)]:
#         picoscope = all_picoscopes[ii]
#         scope2_Boolean = (picoscope.scopeName == 'RightPMT')
#         scope3_Boolean = (picoscope.scopeName == 'SecondRightPMT')
#         if scope2_Boolean or scope3_Boolean:
#             if scope2_Boolean:
#                 iii = 0
#             else:
#                 iii = 1
#             dt = picoscope.timeIntervalns.value*1e-9
#             time_scope = np.linspace(-picoscope.n_bt*dt, picoscope.n_at *dt , picoscope.n_bt+picoscope.n_at)
#             VrepAvg = picoscope.VrepAvg #- picoscope.VbackgroundRepAvg
#             VrepAvgf = np.zeros(np.shape(VrepAvg))
#            # dVrepAvg = np.sqrt(picoscope.VrepStd**2 + picoscope.VbackgroundRepStd**2)
#             #Option to smooth whole thing
#             if 1:
#                 t2smooth = 1e-6 #s
#                # t2smooth = 3e-6
#                 n2smooth = max(int(t2smooth/dt/2)*2+1,3)
#                 nIntervals = int(np.floor(np.shape(VrepAvg)[1]/n2smooth))
#             for i in np.r_[0:picoscope.nCh]:
#                 VrepAvgf[i] = filter_timeseries(VrepAvg[i],n2smooth,2) #smooth intensities
#                 time.sleep(0.1)
#             # Make an array with all channels except last
#             aaa[iii] = np.array(VrepAvgf)[:-1,:]


#     # A2-G2 is PMT pin 9-15
#     # A3 is PMT pin 16 (funny placement because of 7 Chans!)
#     # B3-G3 is PMT pin 17-22
#     allChFiltered = np.r_[aaa[0],aaa[1]]

#     #Plot spectra
#     plt.figure()
#     wCenter = ss.Acton.centralWavelength
# #    wCenter += 4e-9 #nm
#     if ss.Acton.gPerMM == 1800:
#         delta_w = 30e-9
#     elif ss.Acton.gPerMM == 600:
#         delta_w = 114.8e-9
#     if ss.experiment.other.PMT_relays_Boolean:
#         delta_w /= 4
#     wavelengths = np.linspace(wCenter+delta_w,wCenter-delta_w, len(allChFiltered)) #nm
#     tStart = 0
#     tEnd = ss.experiment.PulseGen.pulse_duration*2
#     n2plot = int(np.ceil((tEnd-tStart)/t2smooth))
#     colors = rainbow4plotting(n2plot)
#     i = 0
#     for t2plot in np.linspace(tStart,tEnd,n2plot):
#         ii = np.argmin(np.abs(time_scope-t2plot)) 
#         plt.plot(wavelengths*1e9,-allChFiltered[:,ii]*1e3,'-o',color =colors[i])
#         i += 1
#     plt.xlabel('Wavelength (nm)')
#     plt.ylabel('-Voltage (mV)')
#     plt.title('%i to %i us by dt = %.2f us. (Red to purple).' %(tStart*1e6, tEnd*1e6, (tEnd-tStart)/n2plot*1e6))
#     if 1:
#         plt.grid(visible=True, which='both')
#         plt.gca().xaxis.set_minor_locator(AutoMinorLocator(5))
#         plt.gca().yaxis.set_minor_locator(AutoMinorLocator(5))
#         plt.gca().tick_params(which='both', width=1,direction='in',right='on',top='on')
    
#     plt.savefig(ss.file.folder+fname)
#     #print('Saved %s' %(fname))
#     ##Debug time filter
#     if 1:
#         print('RightPMT avgs',np.mean(all_picoscopes[0].VrepAvg,axis=1))
#         print('LeftPMT avgs', np.mean(all_picoscopes[1].VrepAvg,axis=1))
#         print('Concatenated, rearranged, and time filtered',allChFiltered[:,0])    
#     return()



def plotOnePicoScope(picoscope, ss, show_Vrange_Boolean,print_comments=False):
    fname = '%s_%s.jpg' %(ss.file.fnameRaw, picoscope.scopeName)
    '''Print results'''
    
    # find maximum ADC count value
    # pointer to value = ctypes.byref(maxADC)
    if 1:
        colors = rainbow4plotting(7)
        
        # Create time data   
        dt = picoscope.timeIntervalns.value*1e-9
        time_scope = np.linspace(-picoscope.n_bt*dt, picoscope.n_at *dt , picoscope.n_bt+picoscope.n_at)
     #   print('dt',dt)
        # convert ADC counts data to V
        t2smooth = 0.5e-6 #s
        n2smooth = max(int(t2smooth/dt/2)*2+1,3)
        grey = [0.7, 0.7, 0.7]

        VrepAvg = picoscope.VrepAvg #- picoscope.VbackgroundRepAvg
        VrepAvgf = np.zeros(np.shape(VrepAvg))

        for i in np.r_[0:picoscope.nCh]:
            VrepAvgf[i] = filter_timeseries(VrepAvg[i],n2smooth,filter_type='savgol') #smooth intensities
            time.sleep(0.1)

        if print_comments:
            # Plot trigger 
            plt.figure()
            i2plot = picoscope.i4trigger
            a = picoscope.channels[i2plot].V_range
            plt.plot([time_scope[0]*1e6, time_scope[i2plot]*1e6], np.array([a,a])*1e3, '--', color=colors[i2plot])
            plt.plot(time_scope*1e6, VrepAvg[i2plot][:]*1e3, color=colors[i2plot])
            a = picoscope.trigger.threshold
            plt.plot([time_scope[0]*1e6, time_scope[i2plot]*1e6], np.array([a,a])*1e3, ':', color=colors[i2plot])
            plt.xlabel('Time ($\mu$s)')
            plt.ylabel('Voltage (mV)')
            plt.legend(('Max range','Channel ' + picoscope.channels[i2plot].channel, 'trigger threshold'))
            plt.title('Trigger for %s' %fname)
            a = 2
        
        if 1:
            # Plot channels A-G
            fig, ax = plt.subplots()
            for i in np.r_[0:picoscope.nCh-1]:
                ax2use = ax
                c2use = colors[i]
                if picoscope.softwareNumber == 4000:
                    label = 'Ch %i' % (i)
                else:
                    if i == 0:
                        label = 'V+'
                    if i == 1:
                        label = 'V-'
                    if i == 2:
                        c2use = 'b'
                        twin1 = ax.twinx()
                        plt.ylabel('Pearson Voltage (mV)')
                        twin2 = ax.twinx()
                        plt.ylabel('Current (A)')
                        tkw = dict(size=4, width=1.5)
                        for tt in [twin1, twin2]:
                            tt.yaxis.label.set_color(c2use)
                            tt.tick_params(axis='y', colors=c2use, **tkw)
                        twin2.spines['right'].set_position(("axes", 1.2))
                        ax2use  = twin1
                        label = 'I'
                    if i == 3:
                        label = 'Ch D'
                ax2use.plot(time_scope*1e6, VrepAvg[i]*1e3, '-',color = grey)
                ax2use.plot(time_scope*1e6, VrepAvgf[i]*1e3, '-',color = c2use, label=label)
                #Option to plot range
                Vrange = picoscope.channels[i].V_range
                if picoscope.scopeName == 'Electrical':
                    a = Vrange
                    if i == 2:
                        ylim = np.array(twin1.get_ylim()) #mV
                        if ss.experiment.PulseAmp.PearsonProbeModelNumber == 4100:
                            VbyI = 1
                        elif ss.experiment.PulseAmp.PearsonProbeModelNumber == 411:
                            VbyI = 0.1
                        else:
                            raise Exception('More coding needed')
                        mVtoA_conversion = 1e-3 / VbyI * 10**(ss.experiment.oscilloscopes.attenuation_Iprobe_dB/20) 
                        Ilim = ylim * mVtoA_conversion #A
                        twin2.set_ylim(Ilim)
                else:
                    a = -Vrange
                if np.max(VrepAvg[i]/a) > 0.95:
                    fig.patch.set_facecolor('xkcd:red')
                    print('OVERANGE (more than 95 percent). Ch %i of %s' %(i,picoscope.scopeName))
                if show_Vrange_Boolean:
                    ax2use.plot([time_scope[0]*1e6,time_scope[-1]*1e6],np.array([a,a])*1e3,'--',color = c2use)
                    if picoscope.scopeName == 'Electrical' and i == 2:
                        # Set twin y axis scale
                        twin2.set_ylim(np.array(twin1.get_ylim())*mVtoA_conversion)
            plt.axes(ax)
            
            #plt.plot(time_scope*1e6, VrepAvg[-1][:])    
            plt.xlabel('Time ($\mu$s)')
            plt.ylabel('Voltage (mV)')
            tt = fname
            tt += '\n Channels %s-%s' %(picoscope.channels[0].channel, picoscope.channels[i].channel)
            plt.title(tt)
            if picoscope.softwareNumber == 4000:
                if print_comments:
                    print('skipping legend')
            else:
                plt.legend()
                
            plt.ylabel('Voltage (mV)')
            ylims = plt.gca().get_ylim()
            tt = ss.experiment.PulseGen.pulse_duration *1e6
            plt.plot([tt,tt],ylims,'k--',lw=0.5)
            plt.ylim(ylims)
            
            
        plt.savefig(ss.file.folder+fname)

        return()

if __name__ == "__main__":
    from _measurement_functions import experiment_settings, analysis_settings, all_settings
    from _PulseGen4PMT import PulseGen_settings
    from _Acton4PMT import ActonSettings
    from _process_PMT_functions import sampleInfo, fileInfo
    ee = experiment_settings(scopeMaxTime = 40e-6,nTimes = 1000,
                             VrangesElectrical = [1,1,2,5], 
                             VrangesPMT_Left_Right_SecondRight = [0.01*np.ones(7), 0.01*np.ones(7), 0.01*np.ones(7)],
                        PulseGen = PulseGen_settings(pulse_duration = 10e-6, 
                            nHeatingReps = 1, 
                            pulse_frequency = 100, 
                            )
                            )
    aa = analysis_settings(plot_raw_PicoScope=True)
    sample = sampleInfo()
    file = fileInfo(sample)
    ActonSS = ActonSettings()
    ss = all_settings(ee,aa,[],sample,file,ActonSS)
    all_picoscopes = open_PicoScopes(ee)
    all_picoscopes = setup_PicoScopes(all_picoscopes,ee)
    print('Waiting for trigger...')
    all_picoscopes = collect_PicoScopes(all_picoscopes,ss,n2announce = ee.oscilloscopes.nReps4scope, print_comments=True)
    plot_PicoScopes(all_picoscopes, ss)