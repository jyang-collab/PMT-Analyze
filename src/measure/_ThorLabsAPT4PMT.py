"""
Created on Tue Jan 25 13:48:42 2022

@author: Zack Geballe

Functions to operate the ThorLabs motor that moves the Left PMT.
"""

#import sys
#sys.path.append('C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\thorlabs_apt\\')
import os
import time
import numpy as np
# #os.add_dll_directory("${path_to_working_dlls_directoy}")
# #os.add_dll_directory('C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\thorlabs_apt\\')
# #import ctypes
# # Load DLL into memory.
# #hllDll = ctypes.WinDLL ("'C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\thorlabs_apt\\ehlapi32.dll")
#import sys
# #sys.path.append('C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\thorlabs_apt\\') 
#sys.path.insert(0, 'C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\thorlabs_apt\\')
#from core import * 

# # A hack to make Spyder see .dll file
os.chdir('C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\')
print('Importing ThorLabsAPT4PMT. If new import, please be patient. Import takes 10 sec...')
import thorlabs_apt as apt
print('Import complete')
#os.chdir("C:\\Users\\LabUserR129\\Desktop\\PMT Temperature Table\\code\\")
os.chdir("G:\\shared drives\\pmt temperature table\\g_code\\src\\measure\\")

# import snap7
# import struct
# from snap7.common import Snap7Library
# from snap7.util import *

# If you are using a different location for the library
# Snap7Library(lib_location='C:\\Users\\LabUserR129\\Documents\\GitHub\\thorlabs_apt\\thorlabs_apt\\APT.dll')
# load_library()

class ThorLabsMotorSettings:
    def __init__(self, position = 12):
        self.position = position 

def openThorLabs():
    # print('apt devices list:',apt.list_available_devices())
    motor = apt.Motor(83838460)
    return(motor)

def step_ThorLabs_motor(hh,dx=0.1,print_comments=True):
    if print_comments:
        print('Moving by %.2f.' %(dx))
    hh.move_by(dx,blocking=True)
    return()

def ThorLabs_write_and_wait(hh, x = 12, sleep_time = 0.1,print_comments = True): #mm,s
    if print_comments:
        print('Moving to %.2f mm.' % (x))
    hh.move_to(x,blocking=True)    
    time.sleep(sleep_time)
    sleepBoolean = True
    # while sleepBoolean:
    #     time.sleep(0.1)
    #     sleepBoolean = hh.is_in_motion
    #     is_settled
    #     motor_current_limit_reached
        
    return()
    
if __name__ == "__main__":
    handle = openThorLabs()
    print('Moving home. Wait up to 20 sec.'); handle.move_home(True)
    ThorLabs_write_and_wait(handle, 10)
#    step_ThorLabs_motor(handle,-3)
 #   for x in np.linspace(8, 10, 20):
  #      ThorLabs_write_and_wait(handle, x=x)
