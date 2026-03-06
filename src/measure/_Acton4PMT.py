"""
Created on Friday, Sep 2022

@author: Zack Geballe

Functions to load Acton spectrometer

"""

import pyvisa
import numpy as np
import time

def openActon():
    rm = pyvisa.ResourceManager()
    handle = rm.open_resource('ASRL4::INSTR', timeout = 1000,baud_rate = 9600)
    handle.write_termination = '\r'
    handle.query_termination = '\r'
    return(handle)

def setup_Acton(hh, noWait=False):
    ss = ActonSettings()
    Acton_write_and_wait(hh.Acton, '%i GRATING' % (ss.turretNumber),16)
    Acton_write_and_wait(hh.Acton, '%.3f GOTO' % (ss.centralWavelength*1e9),2)
    return()    

def Acton_write_and_wait(resource,s2write,sleep_time = 2,print_comments = True):
    resource.write(s2write)
    if print_comments:
        print('Sent \'%s\' to Acton. \nWaiting %i s for Acton to move.' %(s2write,sleep_time))
    time.sleep(sleep_time)
    if print_comments:
        print('Waiting time elapsed.')
    return()

def Acton_write_noWait(resource,ssActon):
    resource.write('%i GRATING' % (ssActon.turretNumber))
    time.sleep(0.5) #sec
    resource.write('%.3f GOTO' % (ssActon.centralWavelength*1e9))
    return()
    
class ActonSettings:
    def __init__(self, gPerMM= 150, centralWavelength = 600e-9):
        self.gPerMM = gPerMM
        self.centralWavelength = centralWavelength
        self.blaze = 500
        if gPerMM == 150:
            self.turretNumber = 3
        elif gPerMM == 600:
            self.turretNumber =  2
        elif gPerMM == 1800:
            self.turretNumber = 1
        else:
            print('ERROR: gPerMM must be 150, 600, or 1800')
            raise SystemExit#quit()

if __name__ == "__main__":
    handle = openActon()
    ss = ActonSettings(gPerMM=150,centralWavelength=600e-9)
    #ss = ActonSettings(gPerMM=600, centralWavelength=720e-9)
    #ss = ActonSettings(gPerMM=1800,centralWavelength=720e-9)
    Acton_write_and_wait(handle,'%i GRATING' % (ss.turretNumber),20)
    Acton_write_and_wait(handle, '%.3f GOTO' % (ss.centralWavelength*1e9),2)
    
    # Run Acton Scan
    # for i in np.r_[100:400:100]:
    #     s2send = str(i)+' GOTO'
    #     Acton_write_and_wait(handle,s2send)



''' Failed attempt to wait for Acton to stop moving
This problem is that query of MONO-?DONE always gives " 1 ok" answer
# '''
# def wait4specrometer(initial_delay = 1):
#     print('Waiting',initial_delay, 's')
#     time.sleep(initial_delay)
#     done = 0
#     while done == 0:
#         reply = Spectrometer.query('MONO-?DONE',delay = 1.0)
#         print(reply)
#         if reply[0:2] == ' 1':
#             done = 1
#         else:
#             print('Wait 1 sec')
#             time.sleep(1.0)