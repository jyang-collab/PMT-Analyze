"""
Created on Friday, Sep 2022

@author: Zack Geballe

Functions to operate the Berkeley Nucleonics USB Pulse Generator
"""

import numpy as np
import time
import sys

class PulseGen_settings:    
    def __init__(self,pulse_duration=5e-6, pulse_frequency = 10,
                     nHeatingReps = 1,
                     max_camera_exposure_time_heat = 1,
                     directPulse_ChE_Boolean = False,
                     heatingOnBoolean= True,
                     nRepsBknd_pulseOn = 0,
                     nRepsBknd_pulseOff = 10,
                     # nReps4PulseGen = [], #Will be calculated
                     # shutterPulseWidth = [],#Will be calculated
                     # camera_exposure_time = [],#Will be calculated
                     ):
        self.pulse_duration = pulse_duration
        self.pulse_frequency = pulse_frequency
        self.nHeatingReps = int(nHeatingReps)
        self.heatingOnBoolean = heatingOnBoolean
        self.directPulse_ChE_Boolean = directPulse_ChE_Boolean
        self.shutterPulseWidth = 2*pulse_duration+nHeatingReps/pulse_frequency
        self.camera_exposure_time = nHeatingReps/pulse_frequency+pulse_duration
        self.camera_extra_delay_time = 0 #s. Will be redefined.
        self.nRepsBknd_pulseOn = int(nRepsBknd_pulseOn)
        self.nRepsBknd_pulseOff = int(nRepsBknd_pulseOff)
        self.nReps4PulseGen = nHeatingReps
        if nRepsBknd_pulseOff>0 and nRepsBknd_pulseOn>0 and (nRepsBknd_pulseOn/pulse_frequency < 0.1):
            raise Exception('Please use nRepsBknd_pulseOn / pulse_frequency >= 0.1 sec to avoid the non-debugged error in DELAY and/or DCYCle')
        if nRepsBknd_pulseOff == 0 and nRepsBknd_pulseOn == 0:
            input('Warning: no background will be subtracted becayse nRepsBknd_pulseOff =0 and ..._pulseOn = 0. Press any key to continue.')
        # print('camera_exposure_time (not including camera buffer) = ',self.camera_exposure_time)
        # print('shutterPulseWidth =',self.shutterPulseWidth)
            
def open_PulseGen():
    import pyvisa
    rm = pyvisa.ResourceManager()
    handle = rm.open_resource('ASRL5::INSTR')
    # CHECK NI VISA for ASRL number
    return(handle,rm)


def setup_PulseGen(handle, pp, constant_shutter_option = '', print_comments=False):
    shutter_switching_time_buffer = 30e-3 #s  (Consistent with https://www.thorlabs.com/newgrouppage9.cfm?objectgroup_id=927)
    camera_switching_time_buffer = 50e-6 #s
    t2skip = shutter_switching_time_buffer+camera_switching_time_buffer
    n2skip = np.ceil(t2skip * pp.pulse_frequency)
    t2skip = n2skip/pp.pulse_frequency 
    # print('nReps4PulseGen',pp.nReps4PulseGen)
    # print('n2skip',n2skip)
    
    time.sleep(pp.pulse_duration) # Needed for long pulse durations (e.g. 1 second)

    for iCh in [1,4]: # scope, camera
        handle.write(':PULSe%i:STATE ON' % iCh)
    
    if pp.heatingOnBoolean:        
        handle.write(':PULSe2:STATE ON')
    else:
        handle.write(':PULSe2:STATE OFF')
    
    if constant_shutter_option == '':
        handle.write(':PULSe3:STATE ON')
        set_shutter_position(handle,position = 'closed')
        handle.write(':PULSe3:MODE SING')
        handle.write(':PULSE3:DELAY 0') 
        handle.write(':PULSE3:OUTPut:AMPLitude 4')
        aa = pp.shutterPulseWidth+t2skip+shutter_switching_time_buffer
        handle.write(':PULSe3:WIDTh %f' % (aa))
        if print_comments:
            print('Shutter width = ',aa, 's')
    elif constant_shutter_option == 'closed':
        handle.write(':PULSe3:STATE OFF')
        set_shutter_position(handle,position = 'closed')
    elif constant_shutter_option == 'open':
        handle.write(':PULSe3:STATE OFF')
        set_shutter_position(handle,position = 'open')
    
    if pp.directPulse_ChE_Boolean:
        handle.write(':PULSe5:STATE ON')
    else:
        handle.write(':PULSe5:STATE OFF')
    
    if print_comments:
        print('Pulse freq = ',round(pp.pulse_frequency,1),'Hz')
        print('Skipping %i reps, meaning %f seconds, so that camera and shutter can initiate.' % (n2skip, t2skip))
    
    handle.write(':PULSE0:PERiod %f' % float(1/pp.pulse_frequency))

    handle.write(':PULSE0:MODE BURSt')
    handle.write(':PULSE0:BCOunter %f' % (pp.nReps4PulseGen + n2skip))

    # Ch A,B,D for scope, pulser, directPulserOption. Use Duty Cycle mode 
    for iCh in [1,2,5]:
        handle.write(':PULSe%i:CMODe DCYCle' % iCh) #Sets to duty cycle mode
        handle.write(':PULSE%i:POL NORM' % iCh)
        handle.write(':PULSE%i:DELAY 0' % iCh) 
        handle.write(':PULSE%i:OUTPut:AMPLitude 4' % iCh)
        handle.write(':PULSe%i:WCOunter %i' % (iCh, n2skip)) #Skip
        handle.write(':PULSe%i:PCOunter %i' % (iCh, pp.nReps4PulseGen)) #On duty       
      #  handle.write(':PULSe%i:OCOunter %i' % (iCh, 0)) #Off duty
        
        
    # Ch A and B, for triggering oscilloscope and pulser
    for iCh in [1,2,5]:
        handle.write(':PULSe%i:WIDTh %f' %(iCh, pp.pulse_duration))

    # Cameras. Use single shot.
    handle.write(':PULSe4:STATE ON')
    handle.write(':PULSe4:MODE SING')
    handle.write(':PULSe4:POL NORM')
    handle.write(':PULSe4:OUTPut:AMPLitude 5')
    handle.write(':PULSE4:DELAY %f' % (t2skip+pp.camera_extra_delay_time-camera_switching_time_buffer)) 
    aa = pp.camera_exposure_time+camera_switching_time_buffer
    handle.write(':PULSe4:WIDTh %f' % aa)
    if print_comments:
        print('Camera exposure width = ', aa, 's')


    return()
    

def run_PulseGen(handle,t2sleep = 1.0,print_comments=False):
    time.sleep(t2sleep)
    if print_comments:
        print('*** PULSING ***')
    handle.write(':PULSe0:STATE ON')
    return()

def runContinuousPulseTrain(handle):
    handle.write(':PULSE0:MODE NORM')
    time.sleep(1.0)
    handle.write(':PULSe0:STATE ON')
    return()

def set_shutter_position(handle, position='closed'):
    if position == 'closed':
        handle.write(':PULSe3:POLarity NORMal')
    elif position == 'open':
        handle.write(':PULSe3:POLarity INVerted')
    else:
        raise Exception('position must be closed or open')
    return()

def PulseGen4alignment(handle):
    runContinuousPulseTrain()
    input('Press the Enter key to end.')
    handle.write(':PULSe0:STATE OFF')
    return()

if __name__ == "__main__":
    pp = PulseGen_settings(pulse_duration = 5e-6, nHeatingReps = 20,
                     pulse_frequency = 10, directPulse_ChE_Boolean= True)
    handle, rm = open_PulseGen()
    setup_PulseGen(handle, pp, print_comments = True)
    run_PulseGen(handle)
    #PulseGen4alignment()
  #  runContinuousPulseTrain(handle)
    #handle.write(':PULSe0:STATE OFF')
