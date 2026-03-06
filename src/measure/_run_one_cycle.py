"""
Created on Thu Oct  7 10:19:11 2021

@author: Zack Geballe

Run experiment using a single sequence of Joule heating pulses, while measuring temperature with a PMT array. 
- Option to collect photos
- Option to setup mirrors and lights
- Pulse electricity at low power for resistance measurement
- Setup PulseAmp
- Option to setup spectrometer
- Setup oscilloscope
- Setup pinhole-imaging camera
- Pulse electricity at high power
- Upload data from oscilloscope
- Option to analyze temperature vs. time
"""

import numpy as np
import matplotlib.pyplot as plt
import time
import sys
import json

from analyze._process_functions_general import sampleInfo, fileInfo

from measure._measurement_functions import *
from measure._measurements import openHardware_storeHandles, pulse_and_measT,\
    whiteLightPhotos, set_mirrorsAndlights_for_heating
from measure._PulseGen4PMT import open_PulseGen, run_PulseGen, setup_PulseGen
from measure._Acton4PMT import ActonSettings, Acton_write_noWait
from measure._LabJack4PMT import LabJackDirectMirrors    


def runCycle(settings,print_comments = False):
    settings.experiment.PulseGen = calculate_PulseGen_settings(settings.experiment)
    if print_comments:
        print('Acton will not move if setup was complete')
    #if hassatr(settings.hardware_handles,'Acton'):
    if 'Acton' in settings.hardware_handles.__dict__:
        Acton_write_noWait(settings.hardware_handles.Acton, settings.Acton)        
    
    if settings.experiment.photos.collect_photos_bfh_Boolean:
        whiteLightPhotos(settings, chronology = 'bfh',reset_voltages_Boolean=True)
    else:
        set_mirrorsAndlights_for_heating(settings.hardware_handles,reset_voltages_Boolean=True)
    
    if settings.experiment.pulse_Boolean:
        pulse_and_measT(settings, useCameras=True)
    
    if settings.experiment.photos.collect_photos_afh_Boolean:
        whiteLightPhotos(settings, chronology ='afh')
        LabJackDirectMirrors(settings.hardware_handles.LabJack_T4,'up')
        
    save_metadata(settings)
        
    return()

def save_metadata(settings):
    experiment = settings.experiment
    list_of_dicts = [
        experiment.PulseGen,
        experiment.PulseAmp,
        experiment.PMTs,
        experiment.oscilloscopes,
        experiment.optics_and_lighting,
        experiment.photos,
        experiment.other,
        settings.sample,
        settings.file,
        ]

    # Serialization
    data = {}  
    for dd in  list_of_dicts:
        data2add = dd.__dict__
        #  Add the parent class name
        # data2add= {ll[1]+'_' +str(key): val for key, val in data2add.items()}
        
        data = {**data,**data2add}

    del data['sample']
    del data['Vbank_list']
    del data['T2shade_LeftRight']
    del data['R2shade']
        
    folder = settings.file.folder
    name = '%s_metadata.json' %(settings.file.fnameRaw)
    with open(folder+name, 'w') as write_file:
        json.dump(data, write_file)
    print('Saved',name)
    
    return()


# if __name__ == "__main__":
    
#     ee = experiment_settings(
#         collect_oscilloscope_data = False,
#         collect_photos_bfh_Boolean=False,
#         collect_photos_afh_Boolean=True,
#         PMTBoolean_Left_Right_SecondRight = [True,True,False],
#         VrangesPMT_Left_Right_SecondRight = [0.05*np.ones(7),0.5*np.ones(7),0.01*np.ones(7)],
#         VrangesElectrical = [1,0.5,2,10], #V [1,1,5,10]
#         set_Vbank_Boolean=False, Vbank_write = 5, #18.3
#         saveEachRepBoolean = False,
#         lowV_measurement_Boolean = False, Vbank_lowV = 3,
#         Vbias_PMT_LeftRight = [300,300], #negative Volts
#             exposureTimeWhiteLight = [0.01, 0.1, 0.1], #Near, Far, Pinhole
#           #  exposureTimeHeat = 0.1,
#             cameraGainMatrix = [[0, 0, 0], #dB White light Near, Far, Pinhole
#                             [0, 0, 0]], #dB Heat Near (NA), Far, Pinhole
#             whiteLightDutyCycleMatrix = [[[0.25, 0.4],  #Refl, Trans. Near Left
#                                       [0.2, 0.5],   #Refl, Trans. Far Left
#                                       [0.4, 0.9],   #Refl, Trans. Pinhole Left
#                                       ],  
#                                      [[0.3, 0.9],   #Refl, Trans. Near Right
#                                       [0.2, 0.5],   #Refl, Trans. Far Right 
#                                      [0.13, 0.6],   #Refl, Trans. Pinhole Right
#                                      ]],
#         nTimePoints = 1e3, #default = 1e3
#         PulseGen = PulseGen_settings(pulse_duration = 5e-6, 
#                                      nHeatingReps = 1,
#                                      pulse_frequency = 1000
#                                      )
#         )
             
#     sample = sampleInfo(DAC_name = 'test')
#     ff = fileInfo(sample, file_number = 1, folder = '../outputs/LED/')
#     aa = analysis_settings()
#     hh = openHardware_storeHandles() #hardware handles
#     ActonSS = ActonSettings()
#     settings = all_settings(ee, aa, hh, sample, ff, ActonSS)
#     runCycle(settings)
#     # #close resource manager
#     hh.visa_rm.close()





