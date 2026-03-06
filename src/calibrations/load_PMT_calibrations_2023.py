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

def load_Wlamp_calibrations_2023_1_22(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter < 8: 
            file_num_LR = [21,1]
        else:
            file_num_LR = [22,2]
    elif metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter < 8:
            file_num_LR = [3,3]
        else:
            file_num_LR = [24,4] #Or can use 10,11,12,13,14 for Right side (REPEATS!)
    elif metadata.focusing_lens_fLength == 100:
        if metadata.aperture_diameter < 8:
            file_num_LR = [23,5]
        else:
            file_num_LR = [24,6]
    else:
        raise Exception('focusing lens fLength must by 400, 200, or 100 mm')

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-1-22'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-1-22'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))


def load_Wlamp_calibrations_2023_2_12(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter < 8: 
            file_num_LR = [3,3]
        else:
            file_num_LR = [4,4]
    elif metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter < 8:
            file_num_LR = [16,7] # 11-16 for L, 1 or 7 for R
        else:
            file_num_LR = [2,2] #Or can use 10,11,12,13,14 for Right side (REPEATS!)
    elif metadata.focusing_lens_fLength == 100:
        if metadata.aperture_diameter < 8:
            file_num_LR = [1,5]
        else:
            file_num_LR = [2,6]
    else:
        raise Exception('focusing lens fLength must by 400, 200, or 100 mm')

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-2-12'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-2-12'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))

def load_Wlamp_calibrations_2023_2_20(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter < 8: 
            file_num_LR = [3,3] 
            ## Option to change RightPMT calibration if faster relays used, but lower signal-to-noise
            # if metadata.relays_faster_fastest_Boolean[0]:
            #     file_num_LR[1] = 2 # Really 2
            # elif metadata.relays_faster_fastest_Boolean[1]:
            #     file_num_LR[1] = 1 # 3 or 1
        else:
            file_num_LR = [4,4]
            if any(metadata.relays_faster_fastest_Boolean):
                raise Exception('This table setting was not calibrated')
    elif metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter < 8:
            file_num_LR = [7,7] 
            ## Option to change RightPMT calibration if faster relays used, but lower signal-to-noise
            # if metadata.relays_faster_fastest_Boolean[0]:
            #     file_num_LR[1] = 6
            # elif metadata.relays_faster_fastest_Boolean[1]:
            #     file_num_LR[1] = 5
        else:
            file_num_LR = [8,8] #Or can use 10,11,12,13,14 for Right side (REPEATS!)
            if any(metadata.relays_faster_fastest_Boolean):
                raise Exception('This table setting was not calibrated')
    elif metadata.focusing_lens_fLength == 100:
        if any(metadata.relays_faster_fastest_Boolean):
            raise Exception('This table setting was not calibrated')
        if metadata.aperture_diameter < 8:
            file_num_LR = [7,9]
        else:
            file_num_LR = [8,10]
    else:
        raise Exception('focusing lens fLength must by 400, 200, or 100 mm')

    file_options_Left = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-2-20'), 
            LeftPMTBoolean = True, RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    file_options_Right = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-2-20'), 
            LeftPMTBoolean = False, RightPMTBoolean = True,
            RightPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2023_4_2(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter < 8: 
            file_num_LR = [4,4] # 3 mm
            #file_num_LR = [5,5] # 4.5 mm
        else:
            raise Exception('This table setting was not calibrated')
    elif metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter < 8:
            file_num_LR = [6,6] 
        else:
            file_num_LR = [7,7] 
    elif metadata.focusing_lens_fLength == 100:
        raise Exception('This table setting was not calibrated')
    else:
        raise Exception('focusing lens fLength must by 400, 200, or 100 mm')

    file_options_Left = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-4-2'), 
            LeftPMTBoolean = True, RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    file_options_Right = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-4-2'), 
            LeftPMTBoolean = False, RightPMTBoolean = True,
            RightPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=True))


def load_Wlamp_calibrations_2023_6_4(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400:
        if metadata.aperture_diameter < 8: 
            file_num_LR = [6,6] #1,2, 6 are 3 mm; 4 is 4.5 mm
        else:
            raise Exception('This table setting was not calibrated')
    elif metadata.focusing_lens_fLength == 200:
        if metadata.aperture_diameter < 8:
            file_num_LR = [4,4] 
        else:
            file_num_LR = [5,5] 
    elif metadata.focusing_lens_fLength == 100:
        raise Exception('This table setting was not calibrated')
    else:
        raise Exception('focusing lens fLength must by 400, 200, or 100 mm')


    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-6-4'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-6-4'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))


def load_Wlamp_calibrations_2023_10_4(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2023/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
   # lamp_name = 'test'
    if metadata.focusing_lens_fLength == 400 and metadata.aperture_diameter < 8: 
        file_num_LR = [2,2] #1,2, 6 are 3 mm; 4 is 4.5 mm
    else:
        raise Exception('This table setting was not calibrated')

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2023-10-4'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2023-10-4'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder,edgeCh_shows_ground_loop_Boolean=False))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))

def calibration_TheBlowout_melt_175GPa(dataset):
    T4cal = 4000
    junk, processed_folder = load_folder_2022()
    file_num_LR = [56,56]; tt = [1.4e-6,2.8e-6]
    raw_folder = load_base_folder() + 'Fe/Fe_Inconel5_blowout_May2023_no_each_rep/' 
    file_options_Left = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = 'Inconel5'),file_number = file_num_LR[0],folder=raw_folder,date='2023-6-3'), 
            LeftPMTBoolean = True, RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder,calibration_temperature=T4cal,PlanckFitWhenNoPlateau_trange = tt,edgeCh_shows_ground_loop_Boolean=False))
    file_options_Right = PicoScopeFileOptions(
            fileI = fileInfo(sampleInfo(DAC_name = 'Inconel5'),file_number = file_num_LR[1],folder=raw_folder,date='2023-6-3'), 
            LeftPMTBoolean = False, RightPMTBoolean = True,
            RightPMT = PMTempFile(raw_folder,calibration_temperature=T4cal,PlanckFitWhenNoPlateau_trange = tt,edgeCh_shows_ground_loop_Boolean=False))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))

def load_wavelength_calibrations_2023():
    ## Wavelength ####
    ## Assumes  motor positions: 12 mm, 600 nm
    LL = [[1,6],[8.128e-07, 4.372e-07]] # Aug 25, 2022
    LL = [[1,6],[8.099e-07, 4.360e-07]] # Sept 13, 2022
    
    ## After Jan 20 testing of holographic diffuser, using 600 nm motor center
    RR = [[1,6], [8.210e-07, 3.934e-07]] #Jan 20, 2023, with 200 mm achromat
    
    return(cal_side(Left = processed_wavelengths(LL), Right=processed_wavelengths(RR)))

def load_wavelength_calibrations_2023_2_19():
    ## Wavelength ####
    ## Assumes  motor positions: 12 mm, 660 nm
    LL = [[1,6],[8.099e-07, 4.360e-07]] # Sept 13, 2022
    
    ## After Feb 19 installation of new relays for "faster" and "fastest", using 660 nm motor center
    RR = [[1,6],[7.969e-07, 3.679e-07]]
    RR = [[1,6],[7.980e-07, 3.669e-07]] # Recalculated
    
    return(cal_side(Left = processed_wavelengths(LL), Right=processed_wavelengths(RR)))
#if __name__ == "__main__":
#    raise Exception('Example needed')
#	load_Wlamp_calibrations_2022_9_15()
