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

def load_Wlamp_calibrations_2024_3_6(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2024/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400 and metadata.aperture_diameter < 8: 
        file_num_LR = [1,1]
    else:
        raise Exception('focusing lens fLength must by 400 mm and aperture must be < 8 mm')

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2024-3-6'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2024-3-6'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))

def load_Wlamp_calibrations_2024_6_7(dataset):
   # T_mini_ribbon = 2255 #K ALREADY in METADATA
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += '2024/'
    check_if_folders_exist([raw_folder,processed_folder,dataset.fileI.folder])
    metadata = load_metadata(dataset.fileI)
    lamp_name = 'W-mini-ribbon'
    if metadata.focusing_lens_fLength == 400 and metadata.aperture_diameter < 10: 
        file_num_LR = [4,4]
    else:
        raise Exception('focusing lens fLength must by 400 mm and aperture must be < 8 mm')

    file_options_Left = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[0],folder=raw_folder,date='2024-6-7'), 
			LeftPMTBoolean = True, RightPMTBoolean = False,
			LeftPMT = PMTempFile(raw_folder))
    file_options_Right = PicoScopeFileOptions(
			fileI = fileInfo(sampleInfo(DAC_name = lamp_name),file_number = file_num_LR[1],folder=raw_folder,date='2024-6-7'), 
			LeftPMTBoolean = False, RightPMTBoolean = True,
			RightPMT = PMTempFile(raw_folder))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,always_make_new_Vaverage_file=False))
