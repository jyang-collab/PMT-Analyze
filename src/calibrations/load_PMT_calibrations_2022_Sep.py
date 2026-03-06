"""
Created on Fri, Sep 30, 2022

@author: Zack Geballe

Load calibrations of the PMT from September 2022
- W lamp (i.e. system response)
- wavelength calibration
"""

from analyze._process_functions_general import sampleInfo, fileInfo, load_metadata, check_if_folders_exist, metadata_by_hand
from analyze._process_Picoscope_functions import PicoScopeFileOptions
from analyze._process_PMT_functions import  PMTempFile

from ._load_PMT_calibration_functions import load_Wlamp_calibrations, cal_side, processed_wavelengths, load_folder_2022, load_base_folder

import os.path
#import pdb

def load_Ir_melt_calibration_2022_8_20():
    T_melt_Ir = 2719 # 
    T_mini_coil = 2317
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    raw_folder_R = load_base_folder()+'AmbientP/May2022-Oct2022/'

    file_options_Left = PicoScopeFileOptions(
				fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),file_number = 52,folder=raw_folder,date='2022-9-15'), 
				LeftPMTBoolean = True, RightPMTBoolean = False,
				LeftPMT = PMTempFile(raw_folder,calibration_temperature = T_mini_coil, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions(
				fileI = fileInfo(sampleInfo(DAC_name = 'stump6'),file_number = 14,folder=raw_folder_R,date='2022-8-20',metadata_by_hand = metadata_by_hand()), 
				LeftPMTBoolean = False, RightPMTBoolean = True,
				RightPMT = PMTempFile(raw_folder,calibration_temperature = T_melt_Ir , calibration_emissivity = 1,
                          PlanckFitWhenNoPlateau_trange=[700e-6,750e-6]))

    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder))

def load_Wlamp_calibrations_2022_9_9_100mm(T_mini_lamp = 2255):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),file_number = 52,folder=raw_folder,date='2022-9-15'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,calibration_temperature = 2317, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions( # file 001 or 002
			fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-lamp_100mm'),file_number = 1,folder=raw_folder,date='2022-9-9',metadata_by_hand = metadata_by_hand()), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,calibration_temperature = T_mini_lamp, calibration_emissivity = 1))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=True))

def load_W_mini_coil_2022_9_15(dataset, calibration_temperature):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    lamp_name = 'W-mini-coil'
    file_num_LR = [170,170] # iris
    file_options_Left = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2022-9-15'), 
            LeftPMTBoolean = True, RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    file_options_Right = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2022-9-15'), 
            LeftPMTBoolean = False, RightPMTBoolean = True,
            RightPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,
        always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2022_9_15(dataset):
    # T_mini_coil = 2317 #K
    # TT = T_mini_coil
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    if metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter in [8]: #open
            if 1:#metadata.Vbias_PMT_LeftRight in [[600,650], [0,650]]: # BS to use [700, 750].
                file_num_LR = [43,23]  #2137 K
            #elif metadata.Vbias_PMT_LeftRight == [500,550]:
                #file_num_LR = [170,23] #2518 K, ~ 8 mV
               # print('WARNING in load_PMT_calibrations_2022_Sep.py: Abusing Left-aligned mini-coil lamp data by using it for RightPMT')
            else:
                raise Exception('No calibration at these table conditions')
        else:
            file_num_LR = [46,30]
    else:# metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter == 8: #open
            file_num_LR = [52,1] 
        else:
            file_num_LR = [55,2]
    if metadata.focusing_lens_fLength == 100:
        input('Focusing lens flength seems to be 100 mm. Press any key to continue.')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),file_number = file_num_LR[0],folder=raw_folder,date='2022-9-15'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),file_number = file_num_LR[1],folder=raw_folder,date='2022-9-15'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=True))
	# Left
          # 43 no aperture, 46 aperture, 200 mm
          # 52 no aperture, 55 aperture, 400 mm
    # Right
          # 23 no aperture, 30 aperture, 200 mm
          # 1 no aperture, 2 aperture, 400 mm
	
def load_W_mini_ribbon_2022_10_22(dataset, calibration_temperature):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2022Oct20-Nov23/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 200:
        file_num_LR = [30,30] # iris
        # file_num_LR = [40,40] # no iris
    elif metadata.focusing_lens_fLength == 400:
        file_num_LR = [12,12]  #2255K, 400 mm, 3 mm, 800/850 V, 6/2.5 mV
    else:
        raise Exception('No calibration with this focusing_lens_fLength')
    file_options_Left = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2022-10-22'), 
            LeftPMTBoolean = True, RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    file_options_Right = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2022-10-22'), 
            LeftPMTBoolean = False, RightPMTBoolean = True,
            RightPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,
        always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2022_10_22(dataset,calibration_temperature = []):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2022Oct20-Nov23/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    print('WARNING in load_PMT_calibrations_2022_Sep.py: Abusing Left-aligned mini-coil lamp data by using it for RightPMT')
    if metadata.focusing_lens_fLength == 200:
        if 1:#metadata.aperture_diameter in [4.5, 8]: #open
            if 1: #metadata.Vbias_PMT_LeftRight in [[800,850], [0,850]]:
                lamp_name = 'W-mini-ribbon'
                file_num_LR = [30,30]  #2255K, 200 mm, 4.5 mm, 650/700 V, 7/4 mV
                # file_num_LR = [31,31]  #2255K, 200 mm, 4.5 mm, 600/650 V, 3.5/2 mV
                # file_num_LR = [38,38]  #2255K, 200 mm, 3 mm, 750/800 V, 7/4 mV
                # file_num_LR = [37,37]  #2255K, 200 mm, 3 mm, 700/750 V, 7/4 mV
              #  file_num_LR = [36,36]  #2255K, 200 mm, 3 mm, 650/700 V, 7/4 mV
             #    file_num_LR = [51,51]  #1993K, 200 mm, 4.5 mm, 700/750 V, 5/2 mV, Misaligned
             # #   file_num_LR = [52,52]  #1993K, 200 mm, 4.5 mm, 600/750 V, 1.4/0.6 mV, Misaligned
             #    file_num_LR = [60,60]  #1993K, 200 mm, 4.5 mm, 700/750 V, 5/2 mV
             #    #file_num_LR = [61,61]  #1993K, 200 mm, 4.5 mm, 650/600 V, 3/1.5 mV, 
             #    file_num_LR = [70,70]  #2125, 200 mm, 4.5 mm, 650/700 V, 5/2 mV ,misaligned
             #    file_num_LR = [75,75]  #2125, 200 mm, 4.5 mm, 650/700 V, 5/2 mV 
            
                # T_calib_LeftRight = [190,1880] #K
#                    raise Exception('No calibration at these table conditions')
        else:
            raise Exception('No calibration at these table conditions')
    elif metadata.focusing_lens_fLength == 400:
         if 1:#metadata.aperture_diameter in [4.5, 8]: #open
            if 1: #metadata.Vbias_PMT_LeftRight in [[800,850], [0,850]]:
                lamp_name = 'W-mini-ribbon'
            #    file_num_LR = [4,4]  #1993 K, 400 mm, 4.5 mm, 800/850 V, misaligned, maybe?
              #  file_num_LR = [5,5]  #1993 K, 400 mm, 6 mm, 800/850 V, misaligned, maybe?
                file_num_LR = [12,12]  #2255K, 400 mm, 3 mm, 800/850 V, 6/2.5 mV
            #    file_num_LR = [18,18]  #2255K, 400 mm, 4.5 mm, 700/750 V, 3/2 mV
        #raise Exception('No calibration at these table conditions')
    if metadata.focusing_lens_fLength == 100:
        input('Focusing lens flength seems to be 100 mm. Press any key to continue.')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2022-10-22'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature),edgeCh_shows_ground_loop_Boolean=False)
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2022-10-22'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature),edgeCh_shows_ground_loop_Boolean=False)
    # Option to add calibration T
    if 0:
        file_options_Left.LeftPMT.calibration_temperature = T_calib_LeftRight[0]
        file_options_Right.RightPMT.calibration_temperature =  T_calib_LeftRight[1]
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=True))

def load_W_mini_ribbon_2022_10_17(dataset, calibration_temperature):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    lamp_name = 'W-mini-ribbon'
  #  file_num_LR = [16,16] # no iris, 550,600 V
    file_num_LR = [17,17] # iris
    file_options_Left = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2022-10-17'), 
            LeftPMTBoolean = True, RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    file_options_Right = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2022-10-17'), 
            LeftPMTBoolean = False, RightPMTBoolean = True,
            RightPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,
        always_make_new_Vaverage_file=True))


def load_Wlamp_calibrations_2022_10_17(dataset):
    # T_mini_coil = 2317 #K
    # TT = T_mini_coil
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    print('WARNING in load_PMT_calibrations_2022_Sep.py: Abusing Left-aligned mini-coil lamp data by using it for RightPMT')
    if 1:# metadata.focusing_lens_fLength == 200:
        if 1:#metadata.aperture_diameter in [4.5, 8]: #open
            if 0:
                lamp_name = 'W-mini-coil'
                file_num_LR = [7,7] #1688 K
                T_calib_LeftRight = [190,1880] #K
                file_num_LR = [11,11] #2518 K
              #  file_num_LR = [112,112] #2518 K, iris
                T_calib_LeftRight = [2730,2680] #K
                file_num_LR = [120,120] #2518 K
                file_num_LR = [122,122] #2518 K, iris
                file_num_LR = [130,130] #2518 K
                file_num_LR = [132,132] #2518 K, iris
                T_calib_LeftRight = [2750,2650]
                ########
                file_num_LR = [9,9] #2137 K
                file_num_LR = [107,107]
                file_num_LR = [110,110] #2137 K, iris
                T_calib_LeftRight = [2360,2310] #K
                #############
                lamp_name = 'W-ribbon'
                file_num_LR = [11,11] #2518 K
                file_num_LR = [104,104]
                T_calib_LeftRight = [2680,2630]#K
                ##################
                lamp_name = 'W-ribbon'
                file_num_LR = [2,2] #no iris
 #               file_num_LR = [4,4] #iris
                T_calib_LeftRight = [2692,2692] # real
                #T_calib_LeftRight = [2750,2650]
                ##########
             #   lamp_name = 'W-mini-ribbon'
             #   file_num_LR = [2,2] #no iris
                # file_num_LR = [4,4] #iris
              #  T_calib_LeftRight = [1720,1720] # real ## GOOD FOR Pt melting
                #T_calib_LeftRight = [2750,2650]
                ### 600/650
                # file_num_LR = [5,5] # no iris, misaligned a bit
              #  file_num_LR = [7,7] # no iris, aligned
               # file_num_LR = [9,9] # iris, aligned
                #T_calib_LeftRight = [2125, 2125] #real
#                 ##
                #file_num_LR = [11,11] # no iris, 500/550 V
                #file_num_LR = [13,13] # iris, 500/550 V 
                #file_num_LR = [16,16] # no iris, 550,600 V
               # T_calib_LeftRight = [2255, 2255]
            else:
                if metadata.Vbias_PMT_LeftRight in [[800,850], [0,850]]:
                    lamp_name = 'W-mini-ribbon'
                    file_num_LR = [2,2] #no iris
                    file_num_LR = [4,4] #iris
                    T_calib_LeftRight = [1720,1720] # real ## GOOD FOR Pt melting
                elif metadata.Vbias_PMT_LeftRight in [[600,650],[0,650]]:
                    lamp_name = 'W-mini-ribbon'
                    if 0:
                        file_num_LR = [7,7] # no iris, aligned
                        # file_num_LR = [9,9] # iris, aligned
                        T_calib_LeftRight = [2125, 2125] #real ## Ir melting is 100 K low
                    elif 1:
                        file_num_LR = [16,16] # no iris, 550,600 V
                        file_num_LR = [17,17] # iris
                        T_calib_LeftRight = [2255, 2255] # real ## Ir melting 80 K low
                elif metadata.Vbias_PMT_LeftRight in [[500,550],[450,500],[0,500],[0,450],[0,650],[600,650],[650,700],[550,600],[400,450],[700,750]]:
                    lamp_name = 'W-ribbon'
                    file_num_LR = [2,2] #no iris
                    file_num_LR = [4,4] #iris
                    T_calib_LeftRight = [2692,2692] # real
                else:
                    raise Exception('No calibration at these table conditions')
        else:
            raise Exception('No calibration at these table conditions')
    elif metadata.focusing_lens_fLength == 400:
        raise Exception('No calibration at these table conditions')
    if metadata.focusing_lens_fLength == 100:
        input('Focusing lens flength seems to be 100 mm. Press any key to continue.')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2022-10-17'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2022-10-17'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    # Option to add calibration T
    if 1:
        file_options_Left.LeftPMT.calibration_temperature = T_calib_LeftRight[0]
        file_options_Right.RightPMT.calibration_temperature =  T_calib_LeftRight[1]
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],
        processed_folder,always_make_new_Vaverage_file=True))


def load_W_melt_calibration_2022_10(dataset):
    T_calibration = 3695 #K, real
  #  T_calibration = 3500; print('WARNING: fake T_melt W')
    junk, processed_folder = load_folder_2022()
    raw_folder = load_base_folder() +'AmbientP/Oct2022-Dec2022/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    if metadata.focusing_lens_fLength == 200:
        if 1:#metadata.aperture_diameter == 8: #open
            if 1:#metadata.Vbias_PMT_LeftRight in [[600,650], [0,650]]: # BS to use [700, 750].
                file_num_LR = [27,27]; t4calib = [105e-6,120e-6]; date = '2022-10-15'
                file_num_LR = [25,25]; t4calib = [105e-6, 120e-6]; date = '2022-10-16'
            elif metadata.Vbias_PMT_LeftRight in [[500,550],[550,600],[450,500],[800,850]]:
                file_num_LR = [27,27]; t4calib = [105e-6,120e-6]; date = '2022-10-15' #500,550
                file_num_LR = [25,25]; t4calib = [105e-6,120e-6]; date = '2022-10-16'
                print('WARNING in load_PMT_calibrations_2022_Sep.py: Abusing Left-aligned mini-coil lamp data by using it for RightPMT')
            else:
                raise Exception('No calibration at these table conditions')
        else:
            file_num_LR = [46,30]
    else:# metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter == 8: #open
            file_num_LR = [52,1] 
        else:
            file_num_LR = [55,2]
    if metadata.focusing_lens_fLength == 100:
        input('Focusing lens flength seems to be 100 mm. Press any key to continue.')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = 'vacuum'),file_number = file_num_LR[0],folder=raw_folder,date=date), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,
                edgeCh_shows_ground_loop_Boolean = True,
                calibration_temperature = T_calibration,
                PlanckFitWhenNoPlateau_trange=t4calib))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = 'vacuum'),file_number = file_num_LR[1],folder=raw_folder,date=date), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,
                edgeCh_shows_ground_loop_Boolean = True,
                calibration_temperature = T_calibration,
                PlanckFitWhenNoPlateau_trange=t4calib))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],
                                   processed_folder,
                                   always_make_new_Vaverage_file=True))
    

def load_Ir_melt_Right_W_mini_coil_Left_calibration_2022_10():
    T_melt_Ir = 2719 # 
    T_mini_coil = 2317
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    raw_folder_R = load_base_folder() +'AmbientP/Oct2022-Dec2022/'
    
    file_options_Left = PicoScopeFileOptions(
        fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),file_number = 52,
            folder=raw_folder,date='2022-9-15'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,calibration_temperature = T_mini_coil,
            calibration_emissivity = 1))

    ## Options
    date = '2022-10-3'; ii = 50; tt = [77.7e-6,87.6e-6]
    date = '2022-10-13'; ii = 8; tt = [120e-6,140e-6]
    date = '2022-10-14'; ii = 39; tt = [120e-6,150e-6]
    date = '2022-10-14'; ii = 54; tt = [120e-6, 150e-6]
    file_options_Right = PicoScopeFileOptions(
				fileI = fileInfo(sampleInfo(DAC_name = 'stump6'),file_number = ii,
                folder=raw_folder_R,date=date), 
				LeftPMTBoolean = False, RightPMTBoolean = True,
				RightPMT = PMTempFile(raw_folder,calibration_temperature = T_melt_Ir,
                calibration_emissivity = 1,
                edgeCh_shows_ground_loop_Boolean = True,
                PlanckFitWhenNoPlateau_trange=tt)) # For melting: 77.7e-6,87.6e-6], for freezing: [120e-6, 140e-6]

    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],
                                   processed_folder,
                                   always_make_new_Vaverage_file=True))


def load_melt_calibration_2022_11_2(dataset):
  #  T_calibration = 3695 #K, real
    junk, processed_folder = load_folder_2022()
    raw_folder = load_base_folder() +'AmbientP/Oct2022-Dec2022/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    if metadata.focusing_lens_fLength in [200,400]:
        if 1:#metadata.aperture_diameter == 8: #open
            if 1:#metadata.Vbias_PMT_LeftRight in [[600,650], [0,650]]: # BS to use [700, 750].
                file_num_LR = [19,19]; t4calib = [70e-6,90e-6]; date = '2022-11-2'; DAC_name = 'W_brass_KCl_anvils'
                file_num_LR = [42,42]; t4calib = [70e-6,80e-6]; date = '2022-11-2'; DAC_name = 'Ir_KCl_brass_anvils'
                file_num_LR = [44,44]; t4calib = [70e-6,80e-6]; date = '2022-11-2'; DAC_name = 'Ir_KCl_brass_anvils'
            #       file_num_LR = [17,17]; t4calib = [75e-6,90e-6]; date = '2022-11-2'
            else:
                raise Exception('No calibration at these table conditions')
        else:
            file_num_LR = [46,30]
    elif metadata.focusing_lens_fLength == 100:
        if 1:#metadata.aperture_diameter == 8: #open
            file_num_LR = [28,41]; t4calib = [75e-6,85e-6]; date = '2022-11-2'; DAC_name = 'Pt_brass_KCl_anvils'
    #if metadata.focusing_lens_fLength == 100:
    #    input('Focusing lens flength seems to be 100 mm. Press any key to continue.')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = DAC_name),file_number = file_num_LR[0],folder=raw_folder,date=date), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,
                edgeCh_shows_ground_loop_Boolean = True,
         #       calibration_temperature = T_calibration,
                PlanckFitWhenNoPlateau_trange=t4calib))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = DAC_name),file_number = file_num_LR[1],folder=raw_folder,date=date), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,
                edgeCh_shows_ground_loop_Boolean = True,
        #        calibration_temperature = T_calibration,
                PlanckFitWhenNoPlateau_trange=t4calib))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],
                                   processed_folder,
                                   always_make_new_Vaverage_file=True))
    

def load_corundum_calibration_2022_11_22(dataset):
  #  T_calibration = 3695 #K, real
    junk, processed_folder = load_folder_2022()
    raw_folder = load_base_folder() +'AmbientP/Oct2022-Dec2022/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    if 1:# metadata.focusing_lens_fLength in [200,400]:
        if 1:#metadata.aperture_diameter == 8: #open
            if 1:#metadata.Vbias_PMT_LeftRight in [[600,650], [0,650]]: # BS to use [700, 750].
                file_num_LR = [60,85]; t4calib = [230e-3,250e-3]; date = '2022-11-22'; DAC_name = 'Re_Al2O3_capsule'
            else:
                raise Exception('No calibration at these table conditions')
    #     else:
    #         file_num_LR = [46,30]
    # elif metadata.focusing_lens_fLength == 100:
    #     if 1:#metadata.aperture_diameter == 8: #open
    #         file_num_LR = [28,41]; t4calib = [75e-6,85e-6]; date = '2022-11-2'; DAC_name = 'Pt_brass_KCl_anvils'
    #if metadata.focusing_lens_fLength == 100:
    #    input('Focusing lens flength seems to be 100 mm. Press any key to continue.')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = DAC_name),file_number = file_num_LR[0],folder=raw_folder,date=date), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,
                edgeCh_shows_ground_loop_Boolean = True,
         #       calibration_temperature = T_calibration,
                PlanckFitWhenNoPlateau_trange=t4calib))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = DAC_name),file_number = file_num_LR[1],folder=raw_folder,date=date), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,
                edgeCh_shows_ground_loop_Boolean = True,
        #        calibration_temperature = T_calibration,
                PlanckFitWhenNoPlateau_trange=t4calib))
   # pdb.set_trace()
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],
                                   processed_folder,
                                   always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2022_11_23(dataset,calibration_temperature = []):
    # T_mini_coil = 2317 #K
    # TT = T_mini_coil
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2022Oct20-Nov23/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    print('WARNING in load_PMT_calibrations_2022_Sep.py: Abusing Right-aligned mini-coil lamp data by using it for LeftPMT')
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter < 8: 
            file_num_LR = [3,3]  #2255 K
        else:
            file_num_LR = [4,4]  #2255 K
    elif metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter < 8:
            file_num_LR = [23,23]  #2255 K
        else:
            raise Exception('No calibration at these table conditions')
    elif metadata.focusing_lens_fLength == 100:
        if metadata.aperture_diameter == 8: 
            file_num_LR = [32,32] #2255 K
        else:
            raise Exception('No calibration at these table conditions')
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2022-11-23'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2022-11-23'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,calibration_temperature=calibration_temperature))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=True))


def load_Wlamp_calibrations_2023_1_19(dataset):
    # T_mini_coil = 2317 #K
    # TT = T_mini_coil
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    print('WARNING in load_PMT_calibrations_2022_Sep.py: Abusing Right-aligned mini-coil lamp data by using it for LeftPMT')
    lamp_name = 'W-mini-ribbon'
    file_num_LR = [1,1]  #2255 K, 600/700 V PMT
        
   # file_num_LR = [52,1]
    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-1-19'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-1-19'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))


def load_wavelength_calibrations_2022_9():
    ## Wavelength ####
    ## Assumes  motor positions: 12 mm, 600 nm
    LL = [[1,6],[8.128e-07, 4.372e-07]] # Aug 25, 2022
    LL = [[1,6],[8.099e-07, 4.360e-07]] # Sept 13, 2022

   # wvR =  [[1, 6],[8.161e-07, 3.832e-07]] # Apr 22, 2022
    RR = [[1,6],[8.128e-07, 3.964e-07]] #Aug 20, 2022, with 100 mm achromat focusing lens
    #To deprecate, because it used red channel for linfit: RR = [[1,6], [8.184e-07, 3.947e-07]] #Sept 12, 2022, with 200 mm achromat
    RR = [[1,6], [8.208e-07, 3.935e-07]]#Sept 12, 2022, with 200 mm achromat
#    RR = [[1,6], [8.210e-07, 3.934e-07]] #Jan 20, 2023, with 200 mm achromat
    return(cal_side(Left = processed_wavelengths(LL), Right=processed_wavelengths(RR)))

#if __name__ == "__main__":
#    raise Exception('Example needed')
#	load_Wlamp_calibrations_2022_9_15()
