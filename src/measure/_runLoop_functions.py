"""
Created on Tue Dec 14 12:29:14 2021

@author: Zack Geballe

Various loops to run experiment or calibration while varying 
- PMT table settings
- Values of Vbank

"""
import numpy as np
import matplotlib.pyplot as plt
import time
import sys
import copy
import os
from IPython import get_ipython

from analyze._process_Sequence import process_Seq
from analyze._process_functions_general import sampleInfo, fileInfo
from analyze._process_Picoscope_functions import PicoScopeFileOptions
from analyze._process_PMT_functions import  PMTempFile
from analyze._process_E_functions import ElectricalFile
from analyze._process_photos import glow_detection_by_settings
from measure._PulseGen4PMT import open_PulseGen, run_PulseGen, setup_PulseGen
#from _FLIR4PMT import FLIR_sequence, FLIR_user_settings
from measure._Acton4PMT import ActonSettings, Acton_write_noWait, setup_Acton
from measure._measurements import align_sample, find_prev_fileName
from measure._run_one_cycle import runCycle
#from _T_AutoAnalysisDuringExperiment import run_T_Auto
from measure._smtp4PMT import gmail_alert
from measure._measurement_functions import *


def parseUserCoordinates(ss):
    try:
        xy =np.array(ss.split(',')).astype('int')
    except:
        raise Exception('Error: you must enter two integers separated by a comma, or empty text.')
    return(xy)

def parseUserTemperatureAnalysis(ss,nSeg):
    try:
        nF = 1
        identify_Tm = False
        identify_Tf = False
        if ss != '':
            aa = np.array(ss.split(','))
            nF = aa[0].astype('int')
            if len(aa) > 1:
                nSeg = aa[1].astype('int')      
                if len(aa) > 2:
                    identify_Tm = aa[2].astype('int')
                    if len(aa) > 3:
                        identify_Tf = aa[3].astype('int')
             #   print('Analyzing %i PMT files, filtering each to %i segments...'%(nF, nSeg))
    except:
        raise Exception('Error in parseUserTemperatureAnalysis')
    return(nF,nSeg,identify_Tm,identify_Tf)

def EZ_optics_switch(experiment,add_aperture_Boolean=False,switch_lens_Boolean=False):
    
    #OPTION TO ADD 4.5 mm aperture
    repeatKey = 'r'
    q2add = '\n Enter \'%s\' to proceed, any other key to quit.' % repeatKey
    if add_aperture_Boolean:
        aa = 4.5
        deltaVPMT = 100
        experiment.optics_and_lighting.aperture_diameter = aa
        VV = experiment.PMTs.Vbias_PMT_LeftRight 
        experiment.PMTs.Vbias_PMT_LeftRight = [VV[0]+deltaVPMT, VV[1]+deltaVPMT]
        q1 = 'Adding %.1f mm aperture and increasing V_PMTs by %i V compared to original settings.' % (aa, deltaVPMT)
        q1 += q2add
        iinn = input(q1)
        if iinn != repeatKey:
            raise Exception('Quitting.')
    
    if switch_lens_Boolean:
        ll = 400
        deltaVPMT = 100
        experiment.optics_and_lighting.focusing_lens_fLength = ll
        VV = experiment.PMTs.Vbias_PMT_LeftRight 
        experiment.PMTs.Vbias_PMT_LeftRight = [VV[0]+deltaVPMT, VV[1]+deltaVPMT]
        q1 = 'Switching from 200 to %i mm achromat and increasing V_PMTs by %i V.' % (ll, deltaVPMT)
        q1 += q2add
        iinn = input(q1)
        if iinn != repeatKey:
            raise Exception('Quitting.')
    return()

# def analyze_within_loop(settings,processingOptions):
#     dd = PicoScopeFileOptions(
#             fileI = settings.file,
#             LeftPMTBoolean = False,
#             RightPMTBoolean = False,
#             Electrical = ElectricalFile(),
#                )

#     processedFileNames, allFigs = process_Seq([dd], processingOptions)
#     plt.show()
#     return()


class loop_table_settings:
    def __init__(self,
                 focusing_lens_fLength_list = [200], #mm
                 aperture_diameter_list = [8], #mm
                 Vbias_LeftPMT_list = [750], #V
                 Vbias_extra_for_Right = 50, #V
                 nRepeats = 1,
                 relays_fast_list = [[False,False]],
                 ):
        self.focusing_lens_fLength_list = focusing_lens_fLength_list
        self.aperture_diameter_list = aperture_diameter_list
        self.Vbias_LeftPMT_list = Vbias_LeftPMT_list
        self.Vbias_extra_for_Right = Vbias_extra_for_Right
        self.nRepeats = nRepeats
        self.relays_fast_list = relays_fast_list

def loop_table_by_list(settings,Vbias_LeftPMT_list,Vbias_extra_for_Right = 100, 
                                focusing_lens_fLength_list=[],aperture_diameter_list=[],relays_fast_list = [],
                               number2skip=0, nRepeats =1,realign_each_time_Boolean = False):
    '''A loop to allow user to select a list of table settings (rather than a grid of table settings)'''
    nn = len(Vbias_LeftPMT_list)
    if focusing_lens_fLength_list == []:
        focusing_lens_fLength_list = [200]*nn
    if aperture_diameter_list == []:
        aperture_diameter_list = [4.5]*nn
    if relays_fast_list == []:
        relays_fast_list = [[False,False]]*nn
    settings = change_file_number(settings,delta_file_number = number2skip)
    for ii in np.r_[number2skip:nn]:
        loop_settings = loop_table_settings(
            focusing_lens_fLength_list=[focusing_lens_fLength_list[ii]],
            aperture_diameter_list = [aperture_diameter_list[ii]],
            relays_fast_list = [relays_fast_list[ii]],
            Vbias_LeftPMT_list = [Vbias_LeftPMT_list[ii]],
            Vbias_extra_for_Right = Vbias_extra_for_Right,
            nRepeats = 1)
        loop_table_by_nested_loops(settings,loop_settings, realign_each_time_Boolean = realign_each_time_Boolean)
    return()
        
def loop_table_by_nested_loops(settings, loop_settings,realign_each_time_Boolean=False):
    ''' A loop to allow quick calibration of many table settings'''
    repeatKey = 'r'
    ee = settings.experiment
    ls = loop_settings
    t1 = 'Plan to run %.2f V for %i reps.' % (ee.PulseAmp.Vbank_write, ee.PulseGen.nHeatingReps)
    print(t1)
    t2 = 'Will loop through the following:'
    t2 += '\n  focal lengths: %s mm' % ls.focusing_lens_fLength_list
    t2 += '\n  aperture diameters: %s mm' % ls.aperture_diameter_list
    t2 += '\n  Vbias of LeftPMT: %s V' % ls.Vbias_LeftPMT_list 
    t2 += '\n  with %i repetitions for each.' % ls.nRepeats
    print(t2)
    for fLength in ls.focusing_lens_fLength_list:
        ee.optics_and_lighting.focusing_lens_fLength = fLength
        for aperture in ls.aperture_diameter_list:
            ee.optics_and_lighting.aperture_diameter = aperture
            for fast_Booleans in ls.relays_fast_list:
                ee.PMTs.relays_faster_fastest_Boolean = fast_Booleans
                t2 = 'Please set table to '
                t2 += '\n  %i mm focusing lens' % fLength
                t2 += '\n  %.1f mm aperture' % aperture
                if fast_Booleans[0]:
                    t2 += '\n  Faster PMT relays'
                elif fast_Booleans[1]:
                    t2 += '\n  Fastest PMT relays'
                else:
                    t2 += '\n  Relays off'
                t2 += '\nPress \'%s\' to continue, any other key to quit. ' % repeatKey
                iinn = input(t2)
                if iinn == repeatKey:
                    if realign_each_time_Boolean:
                        input('Please toggle pinhole camera power, wait 10 seconds, then press any key to proceed to re-alignment. ')
                        align_sample(settings, pulse_Boolean = False, file = settings.file)
                    for Vbias_LeftPMT in ls.Vbias_LeftPMT_list:
                        aa = [Vbias_LeftPMT, Vbias_LeftPMT+ls.Vbias_extra_for_Right] 
                        ee.PMTs.Vbias_PMT_LeftRight = aa
                        t3 = 'Setting Vbias PMTs to %i, %i V.' % (aa[0], aa[1])
                        print(t3)
                        for ii in np.r_[0:ls.nRepeats]:
                            t4 = 'Running repetition %i of %i, and saving as %s' % (ii+1, ls.nRepeats, settings.file.fnameRaw)
                            #t4 += '\n  File name %s' % settings.file.fnameRaw
                            print(t4)
                            #q1 = '\'%s\' to run, any other key to quit. ' % (repeatKey)
                            #iinn = input(q1)
                            iinn = repeatKey 
                            if iinn == repeatKey:
                                runCycle(settings)    
                                # Increment file number   
                                settings = change_file_number(settings,delta_file_number = 1)
                            else:
                                print('Quitting.')
                                return()
                else:
                    print('Quitting')
                    return()
    return()

 
def loop_until_glow(settings):#,processingOptions):
    Vbank_list = settings.experiment.other.Vbank_list

    continue_key = 'rrr'
    transition_loops_key = 't'

    if  settings.experiment.other.loop_many_Vbank_Boolean:
        aa = np.array(Vbank_list)
        percent_change = (aa[1:] - aa[:-1])/ aa[:-1]
        mm = np.max(np.abs(percent_change)) 
        if mm > 0.1:
            print('Vbank_list:', [np.round(b*100)/100 for b in Vbank_list])
            iinn = input('WARNING: Vbank_list incluedes changes > 10%. ARE YOU SURE YOU WANT TO PROCEED? \n Press \'rrr\' to continue.')
            if iinn != 'rrr':
                print('Quitting...')
                return()
            
    
    #Warn about overwriting
    query_answered = False
    i = 0
    max_file_num = settings.file.file_number+len(Vbank_list)-1
    while i < len(Vbank_list) and not(query_answered):
        fnameExample = settings.file.fnameRaw+'_metadata.json'
        if os.path.exists(settings.file.folder+fnameExample):
            q1 = 'WARNING: %s exists. Continuing will replace this file, and any others up to file_number %i. ' % (fnameExample,max_file_num)
            q1 += '\n Press %s to continue, any other key to exit.' % continue_key
            iinn = input(q1)
            if iinn == continue_key:
                query_answered = True
                change_file_number(settings,-i)
            else:
                print('Quitting...')
                return()
        else:
            change_file_number(settings,delta_file_number=1)
            i += 1
    change_file_number(settings,delta_file_number=-i)
    
    if settings.experiment.other.stop_when_glowing_Boolean:
        if settings.experiment.photos.cameraGainMatrix[1][0] < 40:
            raise Exception('To search for a glow, please set direct photo gain to something in the range 40-47 dB.')
    
        if settings.experiment.photos.photo_Booleans_matrix[0] != [True,True]:
            raise Exception('To search for a glow, please set photo_Booleans_matrix to [[True, True], [whatever, whatever]].')        
    
        rr = photo_settings().ROI_xy_to_plot
        if settings.experiment.photos.ROI_xy_to_plot != rr:            
            raise Exception('To search for a glow, please set photos.ROI_xy_to_plot to default:',rr)        
        if settings.experiment.photos.max_exposureTimeHeat < 1:
             raise Exception('To search for a glow, please set photos.max_exposureTimeHeat to default: 1 sec')
        
    
    qq = 'Are you sure you want to run the existing settings for Vbank_write in as many of the following settings as required to find a glow?'
    qq += '\nVbank = %s' % Vbank_list
    qq += '\nFiles will be saved as %s through %.3i' % (settings.file.fnameRaw, settings.file.file_number -1 + len(Vbank_list))
    qq += '\n Press \'%s\' to continue' % continue_key
    qq += '\n Any other key to quit.'
    ii = input(qq)
    if ii == continue_key:    
        for ii in np.r_[0:len(Vbank_list)]:
           # try:
            if 1:
                VV = float(Vbank_list[ii]) 
                settings.experiment.PulseAmp.Vbank_write = VV
                t2sleep = 2 #seconds
                print('Waiting %i seconds before next heating run, with Vbank = %.1f V' % (t2sleep, VV))
                print('Press Ctrl C to exit.')
                time.sleep(t2sleep)
                print('Running...')
                runCycle(settings)
                if settings.experiment.other.stop_when_glowing_Boolean:
                    glow_Boolean = glow_detection_by_settings(settings)
                    settings = change_file_number(settings,delta_file_number = 1)
                    if glow_Boolean  == True:
                        message = 'GLOW DETECTED !!! \n Vbank = %.2f V.' % VV 
                        email_extras = '\n %s sample \n %s GPa \n %s' % (settings.sample.material, settings.sample.pressure, settings.sample.DAC_name)
                        print(message)
                        collect_afh_for_previous(settings)
                        gmail_alert(message + email_extras)
                        qq = '\n\'%s\' to continue running through Vbank = %s' % (continue_key,Vbank_list[ii+1:])
                        qq += '\n\'%s\' to control your own voltages' % (transition_loops_key)
                        qq += '\n Any other key to quit.'
                        iinn = input(qq)
                        if iinn == transition_loops_key:
                            loop_with_user_control(settings)#,processingOptions)
                        if iinn != continue_key:
                            print('Quitting...')
                            return()
                    else:
                        print('No glow detected')
                else:
                    settings = change_file_number(settings,delta_file_number = 1)

            #except:
            else:
                gmail_alert('Glow loop ended due to error.')
        message = 'loop_until_glow is complete. No glow was detected.' 
        print(message)
        gmail_alert(message)
    else:
        print('Quitting...')
    return()
            
def loopCycles(settings):#,processingOptions= []):
    if settings.experiment.other.loop_many_Vbank_Boolean:
        loop_until_glow(settings)#,processingOptions)
    else:
        loop_with_user_control(settings)#,processingOptions)
    return()

def collect_afh_for_previous(settings):
    if settings.experiment.other.disable_afh_Boolean:
        print('WARNING:  \'afh\' disabled so that you use \'r\' instead.')
        return()
    print('Collecting afh white light images...')
    old_pulse_Boolean = copy.copy(settings.experiment.pulse_Boolean)
    old_afh = copy.copy(settings.experiment.photos.collect_photos_afh_Boolean)
    settings.experiment.pulse_Boolean = False
    settings.experiment.photos.collect_photos_afh_Boolean = True
    change_file_number(settings,delta_file_number = -1)
    runCycle(settings)
    settings.experiment.pulse_Boolean = old_pulse_Boolean
    settings.experiment.photos.collect_photos_afh_Boolean = old_afh
 #   print('fnum',settings.file.file_number)
    change_file_number(settings,delta_file_number = 1)
 #   print('fnum',settings.file.file_number)
    return()

    


def loop_with_user_control(settings):#,processingOptions):
    ''' The main loop used run a set of pulsed heating experiments with variable voltage, Vbank'''  
    ee = settings.experiment
    hh = settings.hardware_handles
    
    repeatKey = 'r'
    increaseKey = 'i'
    decreaseKey = 'd'
    alignKey = 'a'
    showHeatImagesKey = 'h'
    zoom1Key = 'z'
    zoom2Key = 'zz'
    no_iris_key = 'i'
    collect_prev_afh_key = 'afh' 
    glow_search_key = 'g'
    analyzeT_key = 'T'
    nSegT = 20
    quitKey = 'x'
    analyzeKey = 'p'
    
    percentChange = settings.experiment.PulseAmp.percentChange_Vbank4Loop
    ratio = 1 + percentChange/100
    
    q2 = '\'%s\' to run' % (repeatKey)
    q2 += '\n\'%s\' to increase V %.1f percent (or \'%s%s%s...\' for multiples)'  % (increaseKey, percentChange, increaseKey, increaseKey, increaseKey)
    q2 += '\n\'%s\' to decrease V %.1f percent (or \'%s%s%s...\' for multiples),' % (decreaseKey, percentChange, decreaseKey, decreaseKey, decreaseKey)
    q2 += ' \n\'%s\' to align (add \'%s\' to show previous heat images; add \'%s\' or \'%s\' for zoom; add \'%s\' for \'no-iris\' exposure time' % (alignKey,showHeatImagesKey, zoom1Key,zoom2Key,no_iris_key)
    if not(settings.experiment.other.disable_afh_Boolean):
        q2 += ' \n\'%s\' to collect after heating image and save with previous file number,' % collect_prev_afh_key
    q2 += ' \n\'%s\' to search images for a glow' % (glow_search_key)
  #  q2 += ' \n\'%s\' to analyze temperature data' % (analyzeT_key)
  #  q2 += ' \n\'%s\' for photo analysis' % (analyzeKey)
    q2 += '\n Any other key to quit.'
    
    def print_heating_plan():
        t1 = '\nPlan to run %.2f V for %i reps and save as %s.' % (ee.PulseAmp.Vbank_write, ee.PulseGen.nHeatingReps, settings.file.fnameRaw)
        if not(settings.experiment.oscilloscopes.collect_oscilloscope_data):
            t1 += '\n...WITHOUT collecting oscilloscope data.'
        print(t1)
        return()

    if settings.file.date != settings.file.real_date:
        i1 = input('Warning: files will be saved with wrong date, %s instead of %s. Enter \'%s\' to proceed.' % (settings.file.date, settings.file.real_date, repeatKey))
        if i1 != repeatKey:
            raise Exception('Quitting because user did not type \'r\'.')
    
    iinn = repeatKey
    while iinn == repeatKey:
        fnameExample = settings.file.fnameRaw+'_metadata.json'
        if os.path.exists(settings.file.folder+fnameExample):
            iinn = input('WARNING: %s exists. Running experiment will replace file. Press %s to continue, any key to exit.' % (fnameExample, repeatKey))
            if iinn != repeatKey:
                print('Quitting...')
                return()
        if iinn == repeatKey:
            print_heating_plan()
            iinn = input(q2) 
            while iinn != repeatKey:
                if iinn == '':
                    iinn = ' ' # For ease of coding below
                if iinn == collect_prev_afh_key:
                #    print('fnum',settings.file.file_number)
                    collect_afh_for_previous(settings)
                 #   print('fnum',settings.file.file_number)
                # elif iinn == analyzeKey:
                #     if processingOptions != []:
                #         analyze_within_loop(settings,processingOptions)
                #     else:
                #         raise Exception('run file must send a full set of processingOptions.')
                elif iinn[0] == alignKey:
                    if showHeatImagesKey in iinn:
                        show_heat_Boolean = True
                    else:
                        show_heat_Boolean = False
                    if zoom2Key in iinn:
                        zoom_level = 2
                    elif zoom1Key in iinn:
                        zoom_level = 1
                    else:
                        zoom_level = 0
                    expTWL = settings.experiment.photos.exposureTimeWhiteLight
                    old_expTWL = copy.copy(expTWL[1])
                    if no_iris_key in iinn:
                        rr = settings.experiment.optics_and_lighting.aperture_diameter/8
                        expTWL[1] *= rr**2 #* np.array(experiment.photos.exposureTimeWhiteLight))
               #     print('fnum',settings.file.file_number)
                    align_sample(settings, pulse_Boolean = False,
                                 file = settings.file,
                                 show_heat_Boolean = show_heat_Boolean,
                                 zoom_level = zoom_level)
                    expTWL[1]  = old_expTWL
               #     print('fnum',settings.file.file_number)
                elif iinn[0] == increaseKey:
                    for nn in range(iinn.count(increaseKey)):
                        ee.PulseAmp.Vbank_write = np.round(ee.PulseAmp.Vbank_write*ratio*100)/100
                    print('V_bank increase to %.2f V' % (ee.PulseAmp.Vbank_write))
                elif iinn[0] == decreaseKey:
                    for nn in range(iinn.count(decreaseKey)):
                        ee.PulseAmp.Vbank_write = np.round(ee.PulseAmp.Vbank_write/ratio*100)/100
                    print('V_bank decrease to %.2f V' % (ee.PulseAmp.Vbank_write))
                elif iinn[0] == glow_search_key:
                    glow_Boolean = glow_detection_by_settings(change_file_number(settings,delta_file_number = -1))
                elif iinn == analyzeT_key:
                    q3 = 'Option to choose nFiles, nSegments for filter, identify_Tm Boolean, identify_Tf Boolean.' 
                    q3 += '\n Defaults are 1, %i, 0, 0.' % (nSegT)
                    q3 += '\n Enter to accept defaults.'
                    q3 += '\n %s to return to previous menu. ' % (quitKey)
                    iinn3 = input(q3)
                    while iinn3 != quitKey:
                        nF, nSegT, identify_Tm, identify_Tf = parseUserTemperatureAnalysis(iinn3,nSegT)
                        folder = settings.file.folder
                        BB = settings.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight
                        OneDataSet = PicoScopeFileOptions(fileI =settings.file ,
                                        LeftPMTBoolean = BB[0],
                                        RightPMTBoolean= BB[1],
                                        LeftPMT = PMTempFile(
                                            Ch2use = np.r_[1:6],
                                            identify_Tm = identify_Tm,
                                            identify_Tf = identify_Tf), 
                                        RightPMT = PMTempFile(
                                            Ch2use = np.r_[1:6],
                                            identify_Tm = identify_Tm,
                                            identify_Tf = identify_Tf), 
                                        Electrical = ElectricalFile()
                                        )
                        ii2analyze = np.r_[settings.file.file_number-nF:settings.file.file_number] 
                        try:
                            run_T_Auto(folder,settings.sample,OneDataSet,ii2analyze,nSeg=nSegT)
                            plt.show()
                        except:
                            print('WARNING: run_T_Auto failed. Continuing loop.')
                        iinn3 = input(q3)
                else:
                    print('Quitting.')
                    return()
                print_heating_plan()
                iinn = input(q2)

        ## RUN CYCLE
            runCycle(settings)    
            # Increment file number   
            settings = change_file_number(settings,delta_file_number = 1)
        else:
            print('Quitting.')
            return()
    return()


