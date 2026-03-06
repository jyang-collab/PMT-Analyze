"""
Created on Mon Nov  1 16:36:51 2021

@author: Zack Geballe

This file contains key functions and classes for analyzing PMT data.
""" 
import pdb # For debugging

import os
import time
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import json
from matplotlib.patches import Polygon
from scipy.signal import savgol_filter #for smoothing before plot
from scipy import interpolate
from scipy.optimize import curve_fit
from matplotlib.ticker import (MultipleLocator, FormatStrFormatter,
                               AutoMinorLocator)

from ._process_functions_general import date_summation


class PicoScopeFileOptions:
    def __init__(self,fileI=[],RightPMT=[],LeftPMT=[],PMT_calibrations = [], Electrical=[],
        photo = [], metadata = [], edgeCh_shows_ground_loop_Boolean = False,
                 RightPMTBoolean = True, LeftPMTBoolean = True, ElectricalBoolean = True):
        self.fileI = fileI
        self.LeftPMTBoolean = LeftPMTBoolean
        self.LeftPMT = LeftPMT
        self.RightPMTBoolean = RightPMTBoolean
        self.RightPMT = RightPMT
        self.PMT_calibrations = PMT_calibrations
        self.ElectricalBoolean = ElectricalBoolean
        self.Electrical = Electrical
        self.metadata = metadata
        self.photo = photo
        self.edgeCh_shows_ground_loop_Boolean = edgeCh_shows_ground_loop_Boolean
        # Fill in details 
        if LeftPMTBoolean:
            self.LeftPMT.side = 'Left'
        if RightPMTBoolean:
            self.RightPMT.side = 'Right'

class heatJSON:
    def __init__(self,timeIntervalns=[]):
        self.timeIntervalns = timeIntervalns
    
        #add other attributes in loadPicoScopeDataJSON

def loadPicoScopeDataJSON(folder,fname):
   # pdb.set_trace()
    if date_summation(fname) < 2022.745: # Before Sept 10, 2022
        jData = OLD_loadPicoScopeDataJSON(folder, fname)
    else:
        if not(os.path.exists(folder+fname)):
            print('WARNING in _process_PicoScope_functions: \n%s not found in \n%s' % (fname, folder))
        f = open(folder+fname)
        data = json.load(f)
        jData = heatJSON()
        jData.timeIntervalns = data['timeIntervalns']
        jData.nCh = data['nCh']
        jData.n_bt = data['n_bt']
        jData.n_at = data['n_at']
        jData.i4trigger = data['i4trigger'] 
        jData.V_ranges = data['V_ranges']
        jData.scopeSerialNumber = data['scopeSerialNumber']
        jData.softwareNumber = data['softwareNumber']
        jData.scopeName = data['scopeName'] 
        jData.channels = data['channels']
        jData.channel_ints = data['channel_ints'] 
        jData.V_ranges = data['V_ranges']
        jData.V_range_ints = data['V_range_ints'] 
        jData.analog_offsets = data['analog_offsets'] 
        jData.coupling_ints = data['coupling_ints'] 
        jData.maxADC = data['maxADC']
        jData.Vbank = data['Vbank']
        jData.Vbias_PMT_LeftRight = data['Vbias_PMT_LeftRight']
        
        jData.sourceWavelength =  data['sourceWavelength']
        jData.SpectrometerMotorPositions = np.array(data['SpectrometerMotorPositions'])   
        jData.nRepsPerScanPosition = data['nRepsPerScanPosition']
        
        jData.time = jData.timeIntervalns*1e-9*np.linspace(-jData.n_bt,jData.n_at,jData.n_at+jData.n_bt)
        jData.VtimeAvg = np.array(data['VtimeAvg'])
        jData.Vavg_before_pulse = data['Vavg_before_pulse']
        jData.nReps4scope = data['nReps4scope'] 
        jData.nHeatingReps = data['nHeatingReps']
        jData.VrepAvg = np.array(data['VrepAvg'])
        jData.dVrep = np.array(data['VrepStd'])/np.sqrt(jData.nHeatingReps)    

    return(jData)


def OLD_loadPicoScopeDataJSON(folder,fname):
    
    f = open(folder+fname)
    data = json.load(f)
    dt = data['timeIntervalns']
    n_bt = data['n_bt']
    n_at = data['n_at']
    # Name changes on Nov 12, 2021
    if ('nReps' in data) or ('nHeatingReps' in data):
        VrepAvg = np.array(data['VrepAvg'])
        VtimeAvg = np.array(data['VtimeAvg'])
        sourceWavelength = data['sourceWavelength']
        if 'nReps' in data:
            nHeatingReps = data['nReps']
            dVrep = []
        else:
            nHeatingReps = data['nHeatingReps']
            nReps4scope = data['nReps4scope']
            VrepStd = np.array(data['VrepStd'])
            dVrep = VrepStd/np.sqrt(nHeatingReps)
        #Change on Feb 16, 2022
        if 'Vavg_before_pulse' in data:
            Vavg_before_pulse = data['Vavg_before_pulse']
        else:
            Vavg_before_pulse = []
        if 'ActonCentralWavelengths' in data:
            SpectrometerMotorPositions = np.array(data['ActonCentralWavelengths'])*1e9
        else:
            SpectrometerMotorPositions = np.array(data['SpectrometerMotorPositions'])       
    else:
        nHeatingReps = data['n_reps']
        VrepAvg = np.array(data['avg_V'])        
        VtimeAvg =[]
        sourceWavelength = []
        ActonCentralWavelengths = [650e-9]
      
    jData = heatJSON(timeIntervalns = dt)
    jData.nCh = data['nCh']
    jData.n_bt = n_bt
    jData.n_at = n_at
    jData.time = dt*1e-9*np.linspace(-n_bt,n_at,n_at+n_bt)
    jData.i4trigger = data['i4trigger']
    jData.VrepAvg = VrepAvg
    jData.dVrep = dVrep
    jData.VtimeAvg = VtimeAvg
    jData.Vavg_before_pulse = Vavg_before_pulse
    jData.sourceWavelength = sourceWavelength
    jData.SpectrometerMotorPositions=SpectrometerMotorPositions
        # March 21, 2022 additions
    if 'Vbias_PMT_LeftRight' in data:
        jData.Vbias_PMT_LeftRight = data['Vbias_PMT_LeftRight']
        jData.scanBoolean = data['scanBoolean'] 
        jData.nRepsPerScanPosition =  data['nRepsPerScanPosition']
        jData.grating_gPerMM = data['grating_gPerMM']
        jData.ActonMotorPosition = data['ActonMotorPosition']
        jData.ThorLabsMotorPosition = data['ThorLabsMotorPosition']
        jData.PMT_relays_Boolean = data['PMT_relays_Boolean']
        jData.pulse_duration =  data['pulse_duration'] 
        jData.pulse_frequency =  data['pulse_frequency'] 
  #      jData.modulatePulserBoolean = data['modulatePulserBoolean'] 
   #     jData.nReps2modulate = data['nReps2modulate'] 
        jData.attenuation_Iprobe_dB = data['attenuation_Iprobe_dB'] 
        jData.extra_Rbuffer = data['extra_Rbuffer']
        jData.pulser_name = data['pulser_name']
        if jData.pulser_name == 'black-2022' and fname[:9] == '2022-4-15':
            # EDIT json file because of mistake
            jData.attenuation_Iprobe_dB = 0
    else:
        jData.Vbias_PMT_LeftRight = [0,0]
        jData.scanBoolean = False
        jData.nRepsPerScanPosition = 1
        jData.grating_gPerMM = 150
        jData.ActonMotorPosition = 600
        jData.ThorLabsMotorPosition = 10
        jData.PMT_relays_Boolean = False
        jData.pulse_duration = []
        jData.pulse_frequency = []
        jData.modulatePulserBoolean = False
        jData.nReps2modulate = []     
        jData.attenuation_Iprobe_dB = 10
        jData.extra_Rbuffer = 0
        jData.pulser_name = 'black-2020'
        
    if 'V_ranges' in data: #Additions on Apr 6, 2022
        jData.V_ranges = data['V_ranges']
        jData.scopeSerialNumber = data['scopeSerialNumber']
        jData.softwareNumber = data['softwareNumber']
        jData.scopeName = data['scopeName'] 
        jData.channels = data['channels']
        jData.channel_ints = data['channel_ints'] 
        jData.V_ranges = data['V_ranges']
        jData.V_range_ints = data['V_range_ints'] 
        jData.analog_offsets = data['analog_offsets'] 
        jData.coupling_ints = data['coupling_ints'] 
        jData.maxADC = data['maxADC']
        jData.nReps4scope = data['nReps4scope'] 
        
    #  Deletions on Sept 11, 2022
    if 'set_Vbank_Boolean' in data:
        jData.set_Vbank_Boolean = data['set_Vbank_Boolean']
        jData.Vbank = data['Vbank']
        jData.Vbank_lowV = data['Vbank_lowV'] 
          #  jData.nRepsMirrorBlocking= data['nRepsMirrorBlocking']  
          #  jData.heatWithMirrorBlockingBoolean = data['heatWithMirrorBlockingBoolean'] 
        if 'objective_lens' in data:
            jData.objective_lens = data['objective_lens']
            jData.focusing_lens = data['focusing_lens']
            jData.aperture_diameter = data['aperture_diameter']
        if 'PearsonProbeModelNumber' in data:
            jData.PearsonProbeModelNumber = data['PearsonProbeModelNumber']
            
        if 'nRepsShutterClosed' in data: #Additions on 8-19-2022
            jData.nRepsShutterClosed = data['nRepsShutterClosed']
        if 'heatWithShutterClosedBoolean' in data:
            jData.heatWithShutterClosedBoolean = data['heatWithShutterClosedBoolean']
        if 'nRepsBknd_pulseOn' in data:
            jData.nRepsBknd_pulseOn = nRepsBknd_pulseOn
            jData.nRepsBknd_pulseOff = nRepsBknd_pulseOff
            
    return(jData)

