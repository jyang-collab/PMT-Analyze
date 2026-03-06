"""
Created on Fri Jan 6 2022

@author: Zack Geballe

Classes used for _measurements.py and for analysis

"""
#import numpy as np
#import matplotlib.pyplot as plt
from measure._LabJack4PMT import open_LJ_T4, LabJackLights, LabJackBeamSplitters, LabJackSpectrometerShutter
from measure._PulseGen4PMT import open_PulseGen, set_shutter_position
#from _Acton4PMT import openActon

#raise Exception('I moved openHardware and close_setup to to _measurements.py')

# class openHardware_storeHandles:
#     def __init__(self,LabJack_T4=True,FLIR_cameras=True,PicoScopes = True,PulseGen=True,Keithley = True,Acton = False,ThorLabs=False):
#         if LabJack_T4:
#             self.LabJack_T4 = open_LJ_T4()
#         if PulseGen:
#             try:
#                 handle, rm = open_PulseGen()
#             except:
#                 raise Exception('Failed to initialize Berkeley Nucleonics Pulse Generator. To turn on, press black button once.') 
#             self.PulseGen = handle
#             self.visa_rm = rm
#         if Keithley:
#             from _Keithley_2260_for_PMT import open_Keithley
#             self.Keithley = open_Keithley()
#         if Acton:
#             self.Acton = openActon()
#         if ThorLabs:
#             from _ThorLabsAPT4PMT import openThorLabs
#             self.ThorLabs = openThorLabs()

# In case of error
def close_setup():
    hh = openHardware_storeHandles() #hardware handles
    get_ipython().run_line_magic('matplotlib', 'inline')
    LabJackLights(hh.LabJack_T4,'off')
    #LabJackBeamSplitters(hh.LabJack_T4,'down')
    set_shutter_position(hh.PulseGen,'closed')
    return()