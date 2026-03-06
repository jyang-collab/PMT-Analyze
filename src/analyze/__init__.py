
"""
Created on Sat Oct 1, 2022
@author: Zack Geballe

Load functions for analyze_TR files. 
See also "analyze_TR_EXAMPLE_2022OCTOBER1.py".

"""

import numpy as np
import matplotlib.pyplot as plt
import copy

from ._process_Sequence import process_Seq, find_ii4Experiment, list_datasets,\
 choose_Tlimits, initialize_all_Figs,set_colors4plot
from ._process_functions_general import sampleInfo, fileInfo, JouleHeatingProcessingOptions,\
 timeLimitOptions, metadata_by_hand, save_all_plots_as_one, gsFig, filter_timeseries,\
 clear_folders_for_Zenodo
from ._process_Picoscope_functions import PicoScopeFileOptions
from ._process_PMT_functions import PMT_options, PMTempFile
from ._process_E_functions import E_options, ElectricalFile, saveElectricalFigs
from ._process_PMTvsE_functions import PMTvsE_options, calorimetry_options
from ._process_photos import photo_options, test_list_for_glow_detection
from ._postprocess_JouleHeating import postprocess_JouleHeating, list_for_captions
#from ._calculate_Tm_dTm import plot_plateau_temperature
from .figure_annotations import add_Tm_80GPa_literature, add_Ohta2016_Suehiro2019_data,\
add_Ohta_2023_data,add_Ohta_2025_data,\
add_Hasegawa2024,add_Andrault_2025,\
add_Zhang_2020, add_BerradaSeccoReview, add_Konopkova,add_Yong2019_Silber2018,\
add_Pt_62GPa_Geballe2021,\
add_Pozzo_papers,add_deKoker_2012,add_Kleinschmidt_2023,add_Yin_2024,\
add_shock_EOS_Cv,add_1bar_element_Cv,\
add_Kraus2022, add_Bi_2002,\
reduce_P_to_300K
from ._plot_processed_data import plot_processed_data, simplified_dataset
from ._merge_jpg_functions import cropJPG, wrapText, txtJPG, add_margin, appendImages, jpgs2OnePDF, jpgs2append
from .simulation_results import add_simulations

## ABORTED additions 
# from ._measurement_functions import all_settings, experiment_settings, PulseGen_settings,\
# PulseAmp_settings, PMT_settings, oscilloscope_settings, optics_and_lighting_settings,\
# photo_settings, other_experiment_settings, recalculate_nReps4scope
# from ._scan_functions import plot_spectrometer_calibration


__all__ = ['np',
'plt',
'copy',
'process_Seq', 'find_ii4Experiment', 'list_datasets',
'choose_Tlimits', 'initialize_all_Figs','set_colors4plot',
'sampleInfo', 'fileInfo', 'JouleHeatingProcessingOptions',
'timeLimitOptions', 'metadata_by_hand', 'save_all_plots_as_one','gsFig','filter_timeseries',
'clear_folders_for_Zenodo',
'PicoScopeFileOptions',
'PMT_options', 'PMTempFile',
'E_options', 'ElectricalFile','saveElectricalFigs',
'PMTvsE_options', 'calorimetry_options',
'photo_options', 'test_list_for_glow_detection',
'postprocess_JouleHeating','list_for_captions',
#'plot_plateau_temperature',
'add_Tm_80GPa_literature', 'add_Ohta2016_Suehiro2019_data',
'add_Ohta_2023_data','add_Ohta_2025_data',
'add_Hasegawa2024','add_Andrault_2025',
'add_Zhang_2020', 'add_BerradaSeccoReview', 'add_Konopkova','add_Yong2019_Silber2018',
'add_Pt_62GPa_Geballe2021', 
'add_Pozzo_papers',
'add_deKoker_2012','add_Kleinschmidt_2023','add_Yin_2024',
'add_shock_EOS_Cv','add_1bar_element_Cv',
'add_Kraus2022','add_Bi_2002',
'reduce_P_to_300K',
'plot_processed_data','simplified_dataset',
'cropJPG', 'wrapText', 'txtJPG', 'add_margin', 'appendImages', 'jpgs2OnePDF', 'jpgs2append',
'add_simulations',
## ABORTED additions
# 'all_settings', 'experiment_settings', 'PulseGen_settings',
# 'PulseAmp_settings', 'PMT_settings', 'oscilloscope_settings', 'optics_and_lighting_settings',
# 'photo_settings', 'other_experiment_settings','recalculate_nReps4scope',
# 'plot_spectrometer_calibration',
]
