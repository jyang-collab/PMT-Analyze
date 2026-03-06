"""
Created on Thu Oct  7 10:19:11 2021

@author: Zack Geballe

The main measurements used in pulsed Joule heating, and calibrations of the PMT Table.

"""

import numpy as np
import matplotlib.pyplot as plt
import time
import sys
from scipy.optimize import curve_fit
import imageio
import json
import copy
from matplotlib.ticker import (MultipleLocator, FormatStrFormatter,
                               AutoMinorLocator)


from measure._LabJack4PMT import open_LJ_T4, LabJackLights, LabJack_Vbank, LabJackBeamSplitters,\
     LabJackDirectMirrors, LabJackSpectrometerShutter, LabJack_Vbias_PMT
from measure._Keithley_2260_for_PMT import set_Keithley_IV, read_Keithley_IV
from measure._PicoScope4PMT import open_PicoScopes, setup_PicoScopes, collect_PicoScopes, plot_PicoScopes,\
    rainbow4plotting
from measure._PulseGen4PMT import open_PulseGen, run_PulseGen, setup_PulseGen,\
    runContinuousPulseTrain, set_shutter_position
from measure._FLIR4PMT import start_FLIR, finish_FLIR, acquireOneImage, setup_single_camera,\
    configure_exposure, reset_exposure, set_gain, configure_trigger,\
    open_FLIR, close_FLIR, setup_and_order_all_FLIRs, FLIR_user_settings
from measure._FLIRstream4PMT import plot_image_popout_window#zoom_and_plot_image_popout_window, plot_image_popout_window
from measure._Acton4PMT import Acton_write_and_wait, openActon
from measure._FLIRstream4PMT import streamFLIR
from measure._measurement_functions import *


from analyze._process_PMT import loadPicoScopeDataJSON
from analyze._process_photos import FLIR_max_temperature, photo_options, adjust_image, adjust_image_from_run_settings
from analyze._process_functions_general import fileInfo, sampleInfo, number2string1000, JouleHeatingProcessingOptions
from analyze._process_PMT_functions import TwoParamPlanckFunction


class openHardware_storeHandles:
    def __init__(self,LabJack_T4=True,FLIR_cameras=True,PicoScopes = True,PulseGen=True,Keithley = True,Acton = False,ThorLabs=False):
        if LabJack_T4:
            self.LabJack_T4 = open_LJ_T4()
        if PulseGen:
            try:
                handle, rm = open_PulseGen()
            except:
                raise Exception('Failed to initialize Berkeley Nucleonics Pulse Generator. To turn on, press black button once.') 
            self.PulseGen = handle
            self.visa_rm = rm
        if Keithley:
            from measure._Keithley_2260_for_PMT import open_Keithley
            self.Keithley = open_Keithley()
        if Acton:
            self.Acton = openActon()
        if ThorLabs:
            from measure._ThorLabsAPT4PMT import openThorLabs
            self.ThorLabs = openThorLabs()


def find_prev_fileName(fin):
    n = float(fin[-3:])
    return(fin[:-3]+number2string1000(int(n)-1))



def align_sample(settings, pulse_Boolean = False,
                show_heat_Boolean= False,
                 overlayBoolean=False, file = [], 
                 overlayDeltaXYs = [[0,0],[0,0]],
                 zoom_level = 0):
    ee = settings.experiment
    hh = settings.hardware_handles
    
    set_shutter_position(hh.PulseGen,'open')
    LabJackBeamSplitters(hh.LabJack_T4,'up')

#    %matplotlib auto
    get_ipython().run_line_magic('matplotlib', 'qt')
        
        
    if pulse_Boolean:
        setup_PulseGen_1(hh.PulseGen,pulse_duration = 20e-6,pulse_frequency = 1000)
        runContinuousPulseTrain(hh.PulseGen)
    else:
        # Setup cameras
        for iSide, side,tightening_direction_for_pinhole in zip([1,0],['Right','Left'],['right','left']):    
            for iView,view in zip([0,1],['Direct','Pinhole']):
                if settings.experiment.photos.align_to_FLIR_Booleans_matrix[iView][iSide]:
                    LabJackLights(hh.LabJack_T4, 'on',
                                  duty_cycle_Left =ee.optics_and_lighting.whiteLightDutyCycleMatrix[iSide][iView][iSide],
                                  duty_cycle_Right=ee.optics_and_lighting.whiteLightDutyCycleMatrix[iSide][iView][np.mod(iSide+1,2)]
                                  ) 
                    c2use = FLIR_user_settings(exposure_time = ee.photos.exposureTimeWhiteLight[iView],
                                       gain = ee.photos.cameraGainMatrix[0][iView], 
                                       timeout = 3, 
                                       trigger_type = 'Software',
                                       view = view, side = side,
                                       streaming_zoom_level = zoom_level)
    
                    if show_heat_Boolean: # Show previous hotspot
                        change_file_number(settings, delta_file_number = -1)
                        folder2use = settings.file.folder
                        file2open = '%s_heatPhoto_%s_%s.jpg'%(settings.file.fnameRaw,view,side)
                  #      file2open = '%s_whiteLightPhoto_Pinhole_%s_afh.jpg'%(settings_previous.file.fnameRaw,side)
                        im = imageio.imread(folder2use + file2open)
                        im, im_adjusted = adjust_image_from_run_settings(im,  settings, light_source='heat', view = view)
                        change_file_number(settings, delta_file_number = 1)
                        print('Plotting %s' % file2open)
                        print('Note position of hotspot. Press Enter to continue.')
                        plot_image_popout_window(im_adjusted, c2use.ROI_xy)
                        
                    FLIR_settings, FLIR_system = setup_and_order_all_FLIRs([c2use])
                    print('Align to %s %s camera.' % (side, view))
                    if view == 'Pinhole':
                        print('Tightening horizontal and vertical stages moves sample %s and up.' %  (tightening_direction_for_pinhole ))
                    print('Press enter when done.')
                    if overlayBoolean:
                        oo = file.folder+find_prev_fileName(file.fnameRaw)
                    else:
                        oo = ''
                   
                    streamFLIR(FLIR_settings, iCamera=0, 
                                print_comments = False,
                                overlayFilePathBase=oo,
                                overlayDeltaXY=overlayDeltaXYs[np.mod(iSide,2)])
                    close_FLIR(FLIR_settings, FLIR_system)
                
    #%matplotlib inline
    get_ipython().run_line_magic('matplotlib', 'inline')
        
    if pulse_Boolean:
        hh.PulseGen.write(':PULSe0:STATE OFF')

    LabJackLights(hh.LabJack_T4,'off')
    set_shutter_position(hh.PulseGen,'closed')
    return()

def collect_PMT_linearity(settings, ODs = [0,4], V_PMTs = [600], Ch2analyze = 4,pulse_Boolean = True):
    def save_PMT_linearity_data():
        data = {}
        data['OD'] = OD
        data['V_PMTs'] = V_PMTs
        data['VV'] = VV
        data['dV'] = dV
        data['nHeatingReps'] = settings.experiment.PulseGen.nHeatingReps
        data['pulse_duration'] = settings.experiment.PulseGen.pulse_duration
        data['Ch2analyze'] = Ch2analyze
        
        f2save = '%s_OD%.1f_%sPMT_linearity.json'%(settings.file.fnameRaw[:-4],OD,side2cal)
        with open(settings.file.folder+f2save, 'w') as write_file:
            json.dump(data, write_file)
            print('Saved',f2save)
        return()
    
    side2cal = identify_side4calibration(settings)
    if side2cal == 'Left':
       # from _ThorLabsAPT4PMT import ThorLabs_write_and_wait
        VRangeMax = settings.experiment.oscilloscopes.VrangesPMT_Left_Right_SecondRight[0]        
    else:
        VRangeMax = settings.experiment.oscilloscopes.VrangesPMT_Left_Right_SecondRight[1]
        
    iinn = input('Calibrating %s side. Press enter to continue, and other key to quit.' % side2cal)
    if iinn != '':
        print('Quitting.')
        return()

    for OD in ODs:
        iinn = input('Set OD to %.1f. Then press enter.' % OD)
        VV = []
        dV = []
        for V_PMT in V_PMTs:
            a = np.array(VRangeMax) * 10**-OD * 10**(0.6*(V_PMT-800)/100)
            a = list(a)
            # Avoid setting Vrange higher than allowed, 50 V
            if np.max(a)>50:
                a = [50]*7
            settings.experiment.oscilloscopes.VrangesPMT_Left_Right_SecondRight[0] = a
            settings.experiment.oscilloscopes.VrangesPMT_Left_Right_SecondRight[1] = a
            print('Attempt to set Vrange to %.3f V' % a[Ch2analyze])
            settings.experiment.PMTs.Vbias_PMT_LeftRight = [V_PMT,V_PMT]
          #  input('Set V_PMT to %i V. Then press enter.' % V_PMT)
#            set_shutter_position(settings.hardware_handles.PulseGen,'open')
            pulse_and_measT(settings, useCameras = False,print_comments = False)
            #Option to repeat and compare
            if 1:
                print('Repeating measurement for error estimate.')
                fn = settings.file.fnameRaw 
                settings.file.fnameRaw = fn + '_2'
#                set_shutter_position(settings.hardware_handles.PulseGen,'open')
                time.sleep(0.2)
                pulse_and_measT(settings,useCameras = False,print_comments = False)
                print('scopeMaxTime',settings.experiment.oscilloscopes.scopeMaxTime)
                settings.file.fnameRaw = fn
            a, b = analyze_pulse_intensity(settings,Ch2analyze,side2cal,pulse_Boolean=pulse_Boolean)
            print('pulse height', a)
            print('dV/V', b/a)
            VV.append(a)
            dV.append(b)
            sf = settings.file 
            save_PMT_linearity_data()
            settings.file = fileInfo(settings.sample, file_number = sf.file_number + 1, folder = sf.folder)
    return()

def analyze_pulse_intensity(settings, Ch2analyze = 4,side2cal = 'Left',pulse_Boolean = True):
    jData = loadPicoScopeDataJSON(settings.file.folder,'%s_%sPMT.json' %(settings.file.fnameRaw, side2cal))
    jData2 = loadPicoScopeDataJSON(settings.file.folder,'%s_2_%sPMT.json' %(settings.file.fnameRaw, side2cal))
    if pulse_Boolean:
        pd = settings.experiment.PulseGen.pulse_duration
        t0 = np.max((pd*0.1,1e-6))
        t1 = pd-t0
        ii = np.where((t0 < jData.time) & (jData.time<t1))[0]
        ii_bknd = np.where((jData.time < -t0))[0]
        V_bknd = np.mean(jData.VrepAvg[Ch2analyze][ii_bknd])
        V1 = jData.VrepAvg[Ch2analyze][ii]
        V2 = jData2.VrepAvg[Ch2analyze][ii]
        V_pulse = np.mean(V1)
        dV = V1-V2
        dV = np.mean(dV**2)**0.5
        VV = -V_pulse+V_bknd
    else:
        V1 = np.mean(jData.VrepAvg[Ch2analyze])
        V2 = np.mean(jData2.VrepAvg[Ch2analyze])
        VV= np.abs(V1+V2)/2
        dV = V1-V2
    #    dV = np.std(jData.VrepAvg[Ch2analyze][ii])
    return(VV,dV)


def calibrate_one_spectrometer(settings, wwSource = [473e-9], MotorPosition2calibrate = 650e-9,
                   dwSource = 1e-9, nPositions=10):
    set_PMT_bias(settings)
    side2cal = identify_side4calibration(settings)
    ii = 0
    while ii < len(wwSource):
        wSource = wwSource[ii]
        make_fname_spectrometer_calibration(settings,wSource)
        runKey = 'r'
        alignKey = 'a'
        iinn = input('Deliver %i nm source. Then enter...\n \'%s\' to run,\n \'%s\' to align,\n any other key to plot existing data.' % (wSource*1e9, runKey,alignKey))
        if iinn == alignKey:
            get_ipython().run_line_magic('matplotlib', 'qt')
            align_sample(settings, pulse_Boolean = False)
            get_ipython().run_line_magic('matplotlib', 'inline')
        elif iinn == runKey:
            scanSpectrometer_MonoSource(settings, wSource=wSource, dwSource=dwSource, nPositions = nPositions, side2cal = side2cal)
            ii += 1
        else:
            print('Quitting...')
            return()
    return()

def scanSpectrometer_MonoSource(settings, wSource=473e-9, dwSource=1e-9, nPositions=10, side2cal = 'Left'):
   # nChEachSide = 2.5
    hh = settings.hardware_handles
    '''Setup mirrors'''
#    set_shutter_position(settings.hardware_handles.PulseGen,'open')
    if settings.experiment.photos.collect_photos_bfh_Boolean:
        set_shutter_position(settings.hardware_handles.PulseGen,'open')
        onePhoto(settings,view='Pinhole',side=side2cal,lightSource = '')
        plt.show()
    ''''''
    ch2use = [0,6]
    if side2cal == 'Right':
        if settings.experiment.optics_and_lighting.grating_gPerMM == 150:
            dww = 380
        elif settings.experiment.optics_and_lighting.grating_gPerMM == 600:
            dww = 90
        elif settings.experiment.optics_and_lighting.grating_gPerMM == 1800:
            dww = 30
        else:
            Exception('Grating gPerMM must be 150, 600, or 1800')
        if settings.experiment.other.PMT_relays_Boolean:
            dww /= 2
        dww += 10 #bandwidth of filter
        SpectrometerMotorRange = [wSource*1e9-dww,wSource*1e9+dww]#nm 
    else:
        x1 = np.max((1,10.5-nPositions*0.1))
        x2 = np.min((21,10.5+nPositions*0.1))
        SpectrometerMotorRange = [x1,x2]

    nmPerMove = (SpectrometerMotorRange[1]-SpectrometerMotorRange[0])/nPositions
    ww2scan = np.r_[SpectrometerMotorRange[0]:SpectrometerMotorRange[1]:nmPerMove]
    nPositions = len(ww2scan)  
    if side2cal == 'Right':
        units = 'nm'
    else:
        units = 'mm'
    t2print = 'Scan spectrometer motor from %.2f to %.2f %s in %i steps' %(ww2scan[0], ww2scan[-1],units, nPositions)
    print(t2print)
    
    timePerStep = 0
    for iPosition in range(0,nPositions):
        w = ww2scan[iPosition]
        ### Move motor ###
        if side2cal == 'Right' and iPosition == 0:
            Acton_write_and_wait(hh.Acton, '%i GRATING' % (settings.Acton.turretNumber),0) # no waiting
        if iPosition == 0:
            t2sleep = 4
        else:
            t2sleep = 0.1
        if side2cal == 'Right':
            Acton_write_and_wait(hh.Acton, '%i GOTO' % w, t2sleep, print_comments=False)
        else:
            from measure._ThorLabsAPT4PMT import ThorLabs_write_and_wait
            ThorLabs_write_and_wait(hh.ThorLabs,w,t2sleep)
        if iPosition == 0:
            all_picoscopes = setup_scan(iPosition,nPositions,settings)

        t2sleep2 = max(0.1, settings.experiment.PulseGen.nReps4PulseGen*2/settings.experiment.PulseGen.pulse_frequency)
        run_PulseGen(settings.hardware_handles.PulseGen,t2sleep = t2sleep2, print_comments=True)
        timePerStep = print_scan_update(iPosition, nPositions,timePerStep)

    #Add info to save
    for picoscope in all_picoscopes:
        picoscope.sourceWavelength = wSource
        picoscope.SpectrometerMotorPositions = ww2scan
    
    finish_scan(settings,all_picoscopes,nPositions)
    return()

def setup_scan(iPosition,nPositions,settings):
  #  set_shutter_position(settings.hardware_handles.PulseGen,'open')
    
    nPerPosition = settings.experiment.other.nRepsPerScanPosition
    '''Setup picoscope'''
    chandle = open_PicoScopes(settings.experiment)
    pp = settings.experiment.PulseGen
    pp.nHeatingReps = copy.copy(int(nPositions*nPerPosition)) 
    recalculate_nReps4scope(settings.experiment)
    print('Setting up picoscope')
    all_picoscopes = setup_PicoScopes(chandle,settings.experiment)

    '''Setup single pulse'''
    pp.nHeatingReps = copy.copy(nPerPosition)
    pp.nReps4PulseGen =  nPerPosition
    setup_PulseGen(settings.hardware_handles.PulseGen, pp, constant_shutter_option='open')
    return(all_picoscopes)

def finish_scan(settings,all_picoscopes,nPositions):
    blockWithShutter_and_pulse(settings)

    settings.experiment.PulseGen.nHeatingReps = int(nPositions*settings.experiment.other.nRepsPerScanPosition)
    recalculate_nReps4scope(settings.experiment)
    settings.experiment.PulseAmp.Vbank_read = 0
    all_picoscopes = collect_PicoScopes(all_picoscopes,settings,n2announce = nPositions,print_comments=False)
    plot_PicoScopes(all_picoscopes[:-1], settings,print_comments=True)
    
    '''Return mirrors'''
#    LabJackDirectMirrors(hh.LabJack_T4,'down')
#    LabJackLaserDelivery(hh.LabJack_T4,'no')
    LabJackLights(settings.hardware_handles.LabJack_T4,direction='off')
  #  set_shutter_position(settings.hardware_handles.PulseGen,'closed')
    return()
    
def print_scan_update(iPosition,nPositions,timePerStep):
    if iPosition == 0:
        timePerStep = time.time()
    if iPosition == 1:
        timePerStep = time.time() - timePerStep
    if iPosition > 0:
        t2finish = timePerStep*(nPositions-iPosition-1)
        min2finish = np.floor(t2finish/60)
        sec2finish = t2finish-min2finish*60
        if min2finish == 0:
            t2add = 'Will finish in %.1f sec.' % (sec2finish)
        else:
            t2add = 'Will finish in %.1f min.' % (min2finish+sec2finish/60)
    else:
        t2add = ''
    print('Collection %i of %i complete. %s' %(iPosition+1, nPositions, t2add))
    return(timePerStep)

def flash_lights_once(hh,tOn = 0.1):
    LabJackLights(hh.LabJack_T4)
    time.sleep(tOn)
    LabJackLights(hh.LabJack_T4,direction='off')
    return()

def scanSamplePinholeByHand(settings, nPositions=10):
    side = identify_side4calibration(settings)
    hh = settings.hardware_handles
    '''Setup mirrors and lights'''
    LabJackLights(hh.LabJack_T4,direction='off')
    #set_shutter_position(settings.hardware_handles.PulseGen,'open')

    ''
    t2sleep = 0
    t2print = 'Prepare to scan sample pinhole in %i steps. Lights flash after each pulse to scope.' %(nPositions)
    print(t2print)
    input('Press enter to start.')
    
    timePerStep = 0
    for iPosition in range(0,nPositions):     
        if iPosition == 0:
            all_picoscopes = setup_scan(iPosition,nPositions,settings)
        ccc, cam_list, cc_locations, camera_system, cc_settings = setup_cameras_for_heat(settings)
        run_PulseGen(settings.hardware_handles.PulseGen, t2sleep = t2sleep, print_comments=True)
       # onePhoto(settings,view='Pinhole',side=side,fname2add = number2string1000(iPosition))
        flash_lights_once(hh)
        finish_cameras_for_heat(settings, ccc, cam_list, cc_locations, camera_system, cc_settings,fname2add = number2string1000(iPosition))
        plt.show()        
        timePerStep = print_scan_update(iPosition, nPositions,timePerStep)
        
    #Info to save
    
    finish_scan(settings, all_picoscopes, nPositions)
    return()


def plot_FLIR_with_titles(settings,FLIR_settings,heat_Boolean = False):
    folder = settings.file.folder
    nHeatingReps = settings.experiment.PulseGen.nHeatingReps
    durationHot = settings.experiment.PulseGen.pulse_duration
    for i in np.r_[0:len(FLIR_settings)]:
        tt = FLIR_settings[i].filename
        gain = FLIR_settings[i].gain
        if gain > 0:
            tt += '\n %i dB gain' %(gain)
        if nHeatingReps != [] and nHeatingReps != 1:
            tt += '\n %i reps' % (nHeatingReps)
        im = imageio.imread(folder+FLIR_settings[i].filename)
        if heat_Boolean:
            im, im_adjusted = adjust_image_from_run_settings(im, settings, light_source = 'heat', view= FLIR_settings[i].view)
            bf = settings.experiment.photos.brighten_factor_heat
            if bf != 1:
                tt += '\n %.1f x brightened' % (bf)
        else:
            im, im_adjusted = adjust_image_from_run_settings(im,settings,light_source = 'whiteLight', view = FLIR_settings[i].view)
            
        plt.figure()
        aa = settings.experiment.photos.ROI_xy_to_plot
        xx = aa[0]
        yy = aa[1]
        plt.imshow(im_adjusted[yy[0]:yy[1],xx[0]:xx[1]], origin = 'lower',extent = [*xx,*yy])
        if heat_Boolean:
            tt += FLIR_max_temperature(im, gain,nHeatingReps, durationHot)
#        plt.text(0,yy[1]-yy[0],tt,verticalalignment = 'bottom')
        plt.title(tt,fontsize = 10)
         #   plt.savefig(folder+'test.jpg', bbox_inches = "tight",transparent = False)    
    return()

def find_iSide(side):
    if side == 'Left':
        iSide = 0
    elif side == 'Right':
        iSide = 1
    else:
        raise Exception('\'side\' not recognized')
    return(iSide)

def find_iView(view):
    if view == 'Direct':
        iView = 0
    elif view == 'Pinhole':
        iView = 1
    else:
        raise Exception('\'view\' not recognized')
    return(iView)

def onePhoto(settings,view,side,lightSource='whiteLight',chronology = ''):
    ee = settings.experiment
    iCameraType = 0
    iView = find_iView(view)
    c2use = FLIR_user_settings(trigger_type='None',
                    exposure_time = ee.photos.exposureTimeWhiteLight[iView],
                    gain = ee.photos.cameraGainMatrix[0][iView], 
                    view = view, 
                    side = side,
                    lightSource = lightSource,
                    chronology = chronology,
                    fnameRaw = settings.file.fnameRaw)
    
    iiCamera = [0]
    FLIR_settings, FLIR_system = setup_and_order_all_FLIRs([c2use])
    start_FLIR(FLIR_settings, FLIR_system)#, iiCamera=iiCamera)
    finish_FLIR(FLIR_settings, FLIR_system, outputFolder=settings.file.folder)#, iiCamera=iiCamera)
    plot_FLIR_with_titles(settings, FLIR_settings)
    return()

def whiteLightPhotos(settings, chronology = '', lightDutyCycle= [0.3, 0.1], reset_voltages_Boolean=False):    
    def onePhoto_w_Lights(view='Direct',side='Right'):
        iSide = find_iSide(side)
        iView = find_iView(view)
        dL = ee.optics_and_lighting.whiteLightDutyCycleMatrix[iSide][iView][iSide]
        dR = ee.optics_and_lighting.whiteLightDutyCycleMatrix[iSide][iView][np.mod(iSide+1,2)]
      #  print('Collecting one photo with %.2f Left, %.2f Right duty cycle.' % (dL, dR))
        LabJackLights(hh.LabJack_T4,'on',
              duty_cycle_Left=dL, duty_cycle_Right=dR)
        onePhoto(settings,view,side,chronology =chronology)
        return()
    
    ee = settings.experiment
    hh = settings.hardware_handles
    
    # The careful way to set mirrors is a reset and 0.5 second pause
    if reset_voltages_Boolean:
        pp = ['down','up']
    else:
        pp = ['up']
    for position in pp:
        LabJackBeamSplitters(hh.LabJack_T4, position)
        if position == 'down':
            time.sleep(0.5) 
    
    
    set_shutter_position(settings.hardware_handles.PulseGen,'open')
    time.sleep(0.5) #Wait for mirrors to finish moving
    
    for ii, view in zip([0,1],['Direct','Pinhole']):
        for jj, side in zip([0,1],['Left','Right']):
            if ee.photos.photo_Booleans_matrix[ii][jj]:
                if ee.photos.exposure_time_ratio_list == [1] and ee.optics_and_lighting.whiteLight_ratio_doubleList_ReflTrans == [[1,1]]:
                    onePhoto_w_Lights(view=view,side=side)
                else:
                    print('Running exposure_time_ratio_list = ', ee.photos.exposure_time_ratio_list)
                    print('and whiteLight_ratio_doubleList_ReflTrans', ee.optics_and_lighting.whiteLight_ratio_doubleList_ReflTrans)
                    original_exposure_times = ee.photos.exposureTimeWhiteLight
                    original_whiteLightDutyCycleMatrix = ee.optics_and_lighting.whiteLightDutyCycleMatrix
                    original_fnameRaw = settings.file.fnameRaw
                    kk = 0
                    for r1 in  ee.photos.exposure_time_ratio_list:
                        for r2 in ee.optics_and_lighting.whiteLight_ratio_doubleList_ReflTrans:
                            settings.experiment.photos.exposureTimeWhiteLight = list(r1*np.array(original_exposure_times))
                            mm = np.array(original_whiteLightDutyCycleMatrix)
                            mm = mm*r2
                            settings.experiment.optics_and_lighting.whiteLightDutyCycleMatrix = list(mm)
                            settings.file.fnameRaw = original_fnameRaw + '.%s' % (kk)
                            onePhoto_w_Lights(view = view,side = side)
                            kk += 1
                    settings.experiment.photos.exposureTimeWhiteLight = original_exposure_times
                    settings.experiment.optics_and_lighting.whiteLightDutyCycleMatrix = original_whiteLightDutyCycleMatrix
                    settings.file.fnameRaw = original_fnameRaw
    plt.show()
    
    ### RETURN
    set_mirrorsAndlights_for_heating(hh)
    return()

def set_mirrorsAndlights_for_heating(hh,reset_voltages_Boolean=False):
    LabJackLights(hh.LabJack_T4,'off')
    # The careful way to set mirrors is a reset and 0.5 second pause
    if reset_voltages_Boolean:
        pp = ['up','down']
        t2sleep = 0.3
    else:
        pp = ['down']
        t2sleep = 0
    for position in pp:
        LabJackBeamSplitters(hh.LabJack_T4, position)
        time.sleep(t2sleep)
    set_shutter_position(hh.PulseGen,'closed')
    return()

def blockWithShutter_and_pulse(settings):
    '''Run  normal busts with nRepsBknd_pulseOn and _pulseOff,. No duty cycles, no skipping reps'''
    pp1 = copy.copy(settings.experiment.PulseGen)
    time.sleep(pp1.nReps4PulseGen/pp1.pulse_frequency) #Wait for PulseGen to finish
    # Mirrors up to block, but BS down to avoid accidental light to pinhole through the reverse optical direction
    #LabJackDirectMirrors(settings.hardware_handles.LabJack_T4,'up',BS_down_override=True) 
  #  set_shutter_position(settings.hardware_handles.PulseGen,'closed')
    time.sleep(0.2) #Wait for mirrors to finish moving, 0.1 to 0.2 seconds
    for nReps, heatBoolean in zip([pp1.nRepsBknd_pulseOn,pp1.nRepsBknd_pulseOff],[True,False]):
        if nReps > 0:
            print('Collecting background with %i pulse. Heating = %s.' 
                  % (nReps,heatBoolean))
            pp2 = copy.copy(PulseGen_settings(pulse_duration = pp1.pulse_duration, 
                                    pulse_frequency = pp1.pulse_frequency,
                                    nHeatingReps = nReps, 
                                    heatingOnBoolean = heatBoolean))
            setup_PulseGen(settings.hardware_handles.PulseGen,pp2,constant_shutter_option='closed')
            #time.sleep(1)
            run_PulseGen(settings.hardware_handles.PulseGen)
            time.sleep(pp2.nReps4PulseGen/pp2.pulse_frequency) #Wait for PulseGen to finish
#    LabJackDirectMirrors(settings.hardware_handles.LabJack_T4,'down')
  #  set_shutter_position(settings.hardware_handles.PulseGen,'open')
    return()

def setup_cameras_for_heat(settings):
    user_settings = []
    for ii, view in zip([0,1],['Direct','Pinhole']):
        for jj, side in zip([0,1],['Left','Right']):
            if settings.experiment.photos.photo_Booleans_matrix[ii][jj]:
                user_settings.append(FLIR_user_settings(trigger_type='Hardware', 
                            gain = settings.experiment.photos.cameraGainMatrix[1][ii],
                            view = view, side=side,
                            lightSource = 'heat',
                            chronology = '', 
                            fnameRaw = settings.file.fnameRaw,
#                            brighten_factor = settings.experiment.photos.brighten_factor_heat
                            ))
    FLIR_settings, FLIR_system = setup_and_order_all_FLIRs(user_settings)
    start_FLIR(FLIR_settings, FLIR_system)
    return(FLIR_settings, FLIR_system)


def finish_cameras_for_heat(settings, FLIR_settings, FLIR_system):
    finish_FLIR(FLIR_settings, FLIR_system, outputFolder=settings.file.folder)
    plot_FLIR_with_titles(settings,FLIR_settings,heat_Boolean=True)
    plt.show()
    return()

def set_Vbank(settings, use_Vlow_Boolean = False):
    PulseAmp = settings.experiment.PulseAmp
    if use_Vlow_Boolean:
        VV = PulseAmp.Vbank_lowV
    else:
        VV = PulseAmp.Vbank_write
    if PulseAmp.Vbank_power_supply_name == 'XANTREX':
        LabJack_Vbank(settings.hardware_handles.LabJack_T4,VV)
    elif PulseAmp.Vbank_power_supply_name == 'Keithley':
        set_Keithley_IV(settings.hardware_handles.Keithley, V = VV)       
    else:
        raise Exception('Must use XANTREX or Keithley, or set Vbank by hand.')
        
    time.sleep(0.2)
    return()

def read_Vbank(settings):
    def read_test_V():
        if PulseAmp.Vbank_power_supply_name == 'XANTREX':
            IV = LabJack_Vbank(settings.hardware_handles.LabJack_T4, [],direction='read')
        elif PulseAmp.Vbank_power_supply_name == 'Keithley':
            IV = read_Keithley_IV(settings.hardware_handles.Keithley)
        else: 
            raise Exception('Must use XANTREX or Keithley, or set Vbank by hand.')
        VV = IV[1]
        BB = np.abs(VV-PulseAmp.Vbank_write) > 0.2
        return(VV,BB)
    PulseAmp = settings.experiment.PulseAmp
    VV, BB = read_test_V()
    if BB and PulseAmp.set_Vbank_Boolean and not(settings.experiment.other.loop_many_Vbank_Boolean):
        #Wait 1 second and re-measure
        time.sleep(1)
        VV, BB = read_test_V()
        if BB:
            continueKey = 'r'
            iinn = input('WARNING: Vbank does not equal set point or lowV, despite set_Vbank_Boolean == True. Press \'%s\' to continue, any other key to quit.' %continueKey)
            if iinn != continueKey:
                raise Exception('Quitting...')
    return(VV)
    
def set_PMT_bias(settings):
        #Write and/or read voltages
    if settings.experiment.PMTs.set_Vbias_PMT_Boolean:
        LabJack_Vbias_PMT(settings.hardware_handles.LabJack_T4, settings.experiment.PMTs.Vbias_PMT_LeftRight, direction = 'write')
    else:
        settings.experiment.PMTs.Vbias_PMT_LeftRight = LabJack_Vbias_PMT(settings.hardware_handles.LabJack_T4, direction = 'read')
    return()

def pulse_and_measT(settings, useCameras = True, deliverLaser = False, print_comments= False):
    set_PMT_bias(settings)        
    if settings.experiment.PulseAmp.set_Vbank_Boolean:
        set_Vbank(settings)
    settings.experiment.PulseAmp.Vbank_read = read_Vbank(settings)
    # Setup cameras, mirrors, and oscilloscope
    if useCameras:
        FLIR_settings, FLIR_system = setup_cameras_for_heat(settings)
    if settings.experiment.oscilloscopes.collect_oscilloscope_data:
    #    print('nReps4scope',settings.experiment.oscilloscopes.nReps4scope)
        all_picoscopes = open_PicoScopes(settings.experiment)
        all_picoscopes = setup_PicoScopes(all_picoscopes,settings.experiment)
    setup_PulseGen(settings.hardware_handles.PulseGen,settings.experiment.PulseGen)
    print('Collecting data with %i pulses.' % (settings.experiment.PulseGen.nHeatingReps))
    #print('nReps4scope',settings.experiment.oscilloscopes.nReps4scope)
    run_PulseGen(settings.hardware_handles.PulseGen,print_comments=True)
    blockWithShutter_and_pulse(settings)

   # set_shutter_position(settings.hardware_handles.PulseGen,'closed')
    addToLogFile(settings)
    if useCameras:
        finish_cameras_for_heat(settings,FLIR_settings, FLIR_system)

    if settings.experiment.oscilloscopes.collect_oscilloscope_data:
        if settings.experiment.oscilloscopes.nReps4scope >= 200:
            nn = int(settings.experiment.oscilloscopes.nReps4scope/100)
            print_comments = True
        else:
            nn = 1
        all_picoscopes = collect_PicoScopes(all_picoscopes,settings,n2announce = nn,print_comments = print_comments)
        plot_PicoScopes(all_picoscopes, settings)
        plt.show()
        
        if settings.experiment.PulseAmp.lowV_measurement_Boolean and settings.experiment.PulseAmp.set_Vbank_Boolean:
            ee = settings.experiment
            oldBooleans = copy.copy(ee.oscilloscopes.PMTBoolean_Left_Right_SecondRight)
            oldFname = copy.copy(settings.file.fnameRaw)
            ee.oscilloscopes.PMTBoolean_Left_Right_SecondRight = [False,False,False]
            ee.oscilloscopes.nReps4scope = calc_nReps4scope(ee.PulseGen)
            oldVranges = copy.copy(ee.oscilloscopes.VrangesElectrical)
            Vratio = ee.PulseAmp.Vbank_lowV/ee.PulseAmp.Vbank_write
            ee.oscilloscopes.VrangesElectrical = [oldVranges[0]*Vratio,oldVranges[1]*Vratio,oldVranges[2]*Vratio,oldVranges[3]*Vratio]
            settings.file.fnameRaw += '_afh'
            ## Setup all
            setup_PulseGen(settings.hardware_handles.PulseGen,settings.experiment.PulseGen)
            set_Vbank(settings,use_Vlow_Boolean=True)
            all_picoscopes = open_PicoScopes(ee)
            all_picoscopes = setup_PicoScopes(all_picoscopes, ee)
            # Collect all
            print('Collecting data with %i pulses.' % (settings.experiment.PulseGen.nHeatingReps))
            run_PulseGen(settings.hardware_handles.PulseGen,print_comments=True)
            blockWithShutter_and_pulse(settings)
            all_picoscopes = collect_PicoScopes(all_picoscopes, settings)#,print_comments=True,n2announce =110)
            plot_PicoScopes(all_picoscopes, settings)
            ee.oscilloscopes.PMTBoolean_Left_Right_SecondRight = oldBooleans
            ee.oscilloscopes.VrangesElectrical = oldVranges
            settings.file.fnameRaw = oldFname 
            plt.show()
            
  #  set_shutter_position(settings.hardware_handles.PulseGen,'closed')
    return()


#To watch log file populate, type this into Windows PowerShell
#G:\Shared drives\PMT Temperature Table\outputs\LED> Get-Content "log.txt" -Wait -Tail 1
def addToLogFile(settings):
    logFileName = 'log.txt'
    fObj = open(settings.file.folder+logFileName,'a')
    fObj.write('\n%s \t%s \t%.2f V \t%s reps \t%s s \t%i/%i V_PMT L/R \t %i/%i dB gain Direct/Pinhole ' %
               (settings.file.creationTime,
                settings.file.fnameRaw,
                settings.experiment.PulseAmp.Vbank_read,
                settings.experiment.PulseGen.nHeatingReps,
                settings.experiment.PulseGen.pulse_duration,
                settings.experiment.PMTs.Vbias_PMT_LeftRight[0],
                settings.experiment.PMTs.Vbias_PMT_LeftRight[1],
                settings.experiment.photos.cameraGainMatrix[1][0],
                settings.experiment.photos.cameraGainMatrix[1][1],
                ))
    fObj.close()
    return()

if __name__ == "__main__":
    hh = openHardware_storeHandles() #hardware handles
#    set_mirrorsAndlights_for_heating(hh,reset_voltages_Boolean = True)
