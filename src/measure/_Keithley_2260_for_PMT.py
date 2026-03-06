"""
Created on Thu Sep 29 14:31:01 2022

@author: Zack Geballe

Functions to operate the Keithley 2260 DC power supply.
"""

import pyvisa

def open_Keithley():
    rm = pyvisa.ResourceManager()
    handle = rm.open_resource('ASRL6::INSTR')    
    V_protection = 400
    handle.write('VOLTage:PROTection:LEVel %.1f' % V_protection)
    #aa = Keithley_2260.query('VOLTage:PROTection:LEVel?')
   # print('V protection level:',aa)
    return(handle)

def close_Keithley(handle):
    del handle
    return()
    
def set_Keithley_IV(handle, V = 3, I = 0.1):
   # V += 1e-2 #Failed attempt to stop annoying flashing of Keithley's screen at integer voltages
    handle.write('APPLy %.4f, %.2f' % (V, I))
    return()

def set_Keithley_slew_rate(handle, dVdt = 100):
    handle.write('SOURce:VOLTage:SLEW:RISing %.1f' %dVdt)
    handle.write('SOURce:VOLTage:SLEW:FALLing %.1f' %dVdt)
    result = handle.query('VOLT:SLEW:FALLing?')[:-1]
    print(result)
    return()

def set_Keithley_state(handle, state= 'on'):
    if state == 'on':
        ss = 'ON'
    elif state == 'off':
        ss = 'OFF'
    else:
        raise Exception('Keithley state must be on or off')
    handle.write('OUTPut:STATe:IMMediate %s' % ss)
    return()

def read_Keithley_IV(handle):
    aa = handle.query('APPL?')
    VV = handle.query('MEASure:VOLTage?')[:-1]
    II = handle.query('MEASure:CURRent?')[:-1]
    IV = [float(II),float(VV)]
   # print('IV',IV)
    return(IV)


if __name__ == "__main__":
    handle = open_Keithley()
    set_Keithley_slew_rate(handle)
#    set_Keithley_IV(handle, V = 4)
 #   set_Keithley_state(handle,'on')
  #  read_Keithley_IV(handle)