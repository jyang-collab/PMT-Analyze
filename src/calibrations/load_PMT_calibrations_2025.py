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


def load_Wlamp_calibrations_2025_2_25(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2025/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400 and metadata.aperture_diameter < 10: 
        file_num_LR = [4,4] # 3 or 4
    else:
        file_num_LR = [2,2] # 1 or 2
       # file_num_LR = [4,4] 
        
    # WARNING: V = 10.16 to 10.19 during my longer than normal calibration...not the 10.25 written in Amol's pamphlet

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2025-2-25'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2025-2-25'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))


def load_Wlamp_calibrations_2025_3_20(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2025/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400 and metadata.aperture_diameter < 10: 
        file_num_LR = [1,1] # 2 and 3 are clean; 1 has Amol's computer screen on 
    else:
        raise Exception('Must use 400 mm flength and < 10 mm iris')
       # file_num_LR = [4,4] 
        
    # WARNING: V = 10.16 to 10.19 during my longer than normal calibration...not the 10.25 written in Amol's pamphlet

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2025-3-20'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2025-3-20'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))


def load_Wlamp_calibrations_2025_3_28(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2025/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400 and metadata.aperture_diameter < 10: 
        file_num_LR = [3,3] #3,4 are 400 mm, 3mm iris
    elif metadata.focusing_lens_fLength == 200 and metadata.aperture_diameter < 10: 
        file_num_LR = [5,5] #5, 6 are 200 mm, 4.5 mm iris
    else:
        raise Exception('Must use 400 mm or 200 mm flength and < 10 mm iris')
       # file_num_LR = [4,4] 
        
    # WARNING: V = 10.16 to 10.19 during my longer than normal calibration...not the 10.25 written in Amol's pamphlet

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2025-3-28'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2025-3-28'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))



def load_wavelength_calibrations_2025_3_24():
    ## Wavelength ####
    ## Assumes  motor positions: 12 mm, 660 nm
    LL = [[1,6],[8.126e-07, 4.392e-07]] # March25,2025
    RR = [[1,6],[7.966e-07, 3.684e-07]] #March23,2025
    
    return(cal_side(Left = processed_wavelengths(LL), Right=processed_wavelengths(RR)))