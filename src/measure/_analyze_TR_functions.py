
"""
Created on Sat Oct 1, 2022
@author: Zack Geballe

Load functions for analyze_TR files. 
See also "analyze_TR_EXAMPLE_2022OCTOBER1.py".

"""

import numpy as np
import matplotlib.pyplot as plt
import copy

from _process_Sequence import process_Seq, find_ii4Experiment, list_datasets, choose_Tlimits
from _process_functions_general import sampleInfo, fileInfo, JouleHeatingProcessingOptions,\
 timeLimitOptions, metadata_by_hand, save_all_plots_as_one
from _process_Picoscope_functions import PicoScopeFileOptions
from _process_PMT_functions import PMT_options, PMTempFile
from _process_E_functions import E_options, ElectricalFile
from _process_PMTvsE_functions import PMTvsE_options, calorimetry_options
from _process_photos import photo_options, test_list_for_glow_detection
from _postprocess_JouleHeating import postprocess_JouleHeating
#from _calculate_Tm_dTm import plot_plateau_temperature
from _load_PMT_calibration_functions import PMT_calibrations, load_base_folder
from figure_annotations import add_Tm_80GPa_literature, add_Ohta_resistivity_data

from load_PMT_calibrations_2023 import load_Wlamp_calibrations_2023_1_22,\
    load_wavelength_calibrations_2023,\
    load_wavelength_calibrations_2023_2_19,\
    load_Wlamp_calibrations_2023_2_12,\
    load_Wlamp_calibrations_2023_2_20

from load_PMT_calibrations_2022_Sep import load_wavelength_calibrations_2022_9,\
    load_Ir_melt_Right_W_mini_coil_Left_calibration_2022_10,\
    load_Wlamp_calibrations_2022_9_9_100mm,\
    load_Wlamp_calibrations_2022_9_15,\
    load_W_mini_coil_2022_9_15,\
    load_Ir_melt_calibration_2022_8_20,\
    load_W_melt_calibration_2022_10,\
    load_Wlamp_calibrations_2022_10_17,\
    load_W_mini_ribbon_2022_10_17,\
    load_Wlamp_calibrations_2022_10_22,\
    load_W_mini_ribbon_2022_10_22,\
    load_melt_calibration_2022_11_2,\
    load_corundum_calibration_2022_11_22,\
    load_Wlamp_calibrations_2022_11_23,\
    load_Wlamp_calibrations_2023_1_19

from load_PMT_calibrations_2022_Jun import  load_wavelength_calibrations_2022_4,\
    load_Wlamp_calibrations_2022_4_25,\
    load_Wlamp_calibrations_2022_4_18,\
    load_Wlamp_calibrations_2022_6_6


from load_PMT_calibrations_2022_Jun import load_Wlamp_calibrations_2022_8_4
