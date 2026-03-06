"""
Created on Friday, Sep 2022

@author: Zack Geballe

Functions to operate the T4 LabJack
"""
import time
import numpy as np
from labjack import ljm

def open_LJ_T4():
    # Open first found LabJack
    handle = ljm.openS("T4", "ANY", "ANY")  # T4 device, Any connection, Any identifier
    
    info = ljm.getHandleInfo(handle)
   # print("Opened a LabJack with Device type: %i, Connection type: %i,\n"
   #       "Serial number: %i, IP address: %s, Port: %i,\nMax bytes per MB: %i" %
   #       (info[0], info[1], info[2], ljm.numberToIP(info[3]), info[4], info[5]))
    
    deviceType = info[0]
    return(handle)

def V_LJ_converter(V1, direction='write', name='XANTREX V'):
    full_Vout = 0
    if name == 'XANTREX V' and direction == 'write':
        full_Vout = 60 #V
        full_Vin = 5 #V
    if name == 'XANTREX V' and direction == 'read':
        full_Vout = 60*11.07/10.0 #V
        full_Vin = 10 #V
    if name == 'XANTREX I' and direction == 'read':
        full_Vout = 18 #A
        full_Vin = 10 #V
    if name == 'SRS1250 V':# and direction == 'read':
        full_Vout = 1250 #V
        full_Vin = 10
    if name == 'SRS2500 V':# and direction == 'read':
        if direction == 'write':
            V1 -= 3.5 #empirical voltage offset
        full_Vout = 2500 #V
        full_Vin = 10
    if full_Vout: # Found the correct conversion
        r = full_Vin/full_Vout 
        if direction == 'write':
            V2 = np.array(V1)*r
        else:
            V2 = np.array(V1)/r
    else:
        print('Name and direction not found in V_LJ_converter')
        quit()
    return(V2)

def LabJack_Vbias_PMT(handle, V2write = [10,10],direction = 'read'):
    if direction == 'read':
        results = ljm.eReadNames(handle, 2, ["AIN2","AIN3"])
        Vbias_PMT_LR = [
            int(V_LJ_converter(results[0], direction='read',name = 'SRS2500 V')),
            int(V_LJ_converter(results[1], direction='read',name = 'SRS1250 V'))
            ]
        print('Vbias_PMT_LR, in _LabJack4PMT.py:',Vbias_PMT_LR)
    elif direction == 'write':
       aNames = ["TDAC4","TDAC5"]
       aValues = [V_LJ_converter(V2write[0],direction='write',name = 'SRS2500 V'),
                  V_LJ_converter(V2write[1],direction='write',name = 'SRS1250 V')]
       results = ljm.eWriteNames(handle,len(aNames),aNames, aValues)
       Vbias_PMT_LR = [0,0]
    return(Vbias_PMT_LR)

def LabJack_Vbank(handle, V2write, direction = 'write'):
    ljm.eWriteNames(handle, 1,
                    ["DIO_ANALOG_ENABLE"],
                    [0x000])
    if direction == 'write':
        if V2write < 61.2 and V2write>=0:
            aNames = ['DAC0']
            aValues = [V_LJ_converter(V2write, direction = 'write',name = 'XANTREX V')]
            results = ljm.eWriteNames(handle, len(aNames), aNames, aValues)
        else:
            print('ERROR:  0 <= V < 61.2')
            raise SystemExit#quit()
        ljm.eWriteNames(handle, len(aNames), aNames, aValues)
        return()
    else:
        results = [0,0]
        n2sum = 100 #Average readout to get a good reading of current
        for i in np.r_[0:n2sum]:
            results += np.array(ljm.eReadNames(handle,2,["AIN1","AIN0"]))
        results /= n2sum
        IV_read = [
            V_LJ_converter(results[0],direction='read',name = 'XANTREX I'), #Amps
            V_LJ_converter(results[1],direction='read',name = 'XANTREX V') #Volts
            ]
       # print('IV_read',IV_read)
        return(IV_read)

def LabJackDirectMirrors(handle, direction = 'up', BS_down_override = False):
    aNames = ['CIO1','CIO2','EIO3']
    if direction == 'up':
        aValues = [5,5,5]
        if BS_down_override:
            aValues[1] = 0
    elif direction =='down':
        aValues = [0,0,0]
    else:
        print('ERROR: direction must be \'up\' or \'down\' ')
        raise SystemExit#quit()
    
    ljm.eWriteNames(handle, len(aNames), aNames, aValues)
    return()

def LabJackBeamSplitters(handle, direction = 'up'):
    aNames = ['CIO3','EIO1']
    if direction == 'up':
        aValues = [5,5]
    elif direction =='down':
        aValues = [0,0]
    else:
        print('ERROR: direction must be \'up\' or \'down\' ')
        raise SystemExit#quit()
    
    ljm.eWriteNames(handle, len(aNames), aNames, aValues)
    return()

# def LabJackLaserDelivery(handle, direction = 'yes'):
#     aNames = ['EIO0','EIO3']
#     if direction == 'yes':
#         aValues = [5,5]
#     elif direction =='no':
#         aValues = [0,0]
#     else:
#         print('ERROR: direction must be \'yes\' or \'no\' ')
#         raise SystemExit#quit()
    
#     ljm.eWriteNames(handle, len(aNames), aNames, aValues)
#     return()
    
    ljm.eWriteNames(handle, len(aNames), aNames, aValues)
    return()    

def LabJackSpectrometerShutter(handle, direction = 'open'):
    aNames = ['EIO6']
    if direction == 'open':
        aValues = [5]
    elif direction =='closed':
        aValues = [0]
    else:
        print('ERROR: direction must be \'open\' or \'closed\' ')
        raise SystemExit#quit()
    
    ljm.eWriteNames(handle, len(aNames), aNames, aValues)
    return()

def LabJackLights(handle, direction='on', duty_cycle_Left=0.5, duty_cycle_Right=0.5,  frequency=10000):
    # Configure the PWM output and counter.
    # For the T4, use FIO6 (DIO6) for the PWM output
    for pwmDIO, duty_cycle in zip([7,6],[duty_cycle_Left,duty_cycle_Right]):
        duty_cycle = np.max((1e-3,np.min((duty_cycle,1))))
        # Set FIO and EIO lines to digital I/O.
        ljm.eWriteNames(handle, 1,
                        ["DIO_INHIBIT"],
                        [0xFBF])
        aNames1 = [ "DIO%i_EF_ENABLE" % pwmDIO]
        aValues1 = [0]
        roll_value = int(80e6/frequency) #80 MHz count rate
        config_A = int(roll_value*duty_cycle)
        aNames2 = ["DIO_EF_CLOCK0_ENABLE","DIO_EF_CLOCK0_DIVISOR", "DIO_EF_CLOCK0_ROLL_VALUE",
                  "DIO%i_EF_INDEX" % pwmDIO, "DIO%i_EF_CONFIG_A" % pwmDIO]
        if direction=='on':
            aValues2 = [1,1, roll_value,
                   1, config_A]
           # print('Lights on')
        elif direction == 'off':
            aValues2 = [0,0, roll_value,
                   0, config_A]
            #print('Lights off')
        else:
            print('ERROR: direction must be \'on\' or \'off\' ')
            raise SystemExit#quit()
    #   print('Disabling...')
        results1 = ljm.eWriteNames(handle, len(aNames1), aNames1, aValues1)
       # print('Set PWM frequency')
        results2 = ljm.eWriteNames(handle, len(aNames2), aNames2, aValues2)
        #time.sleep(1.0)
        aValues1 = [1]
    #        print('Enabling')
        results1 = ljm.eWriteNames(handle, len(aNames1), aNames1, aValues1)


    return()


if __name__ == "__main__":
    handle = open_LJ_T4()
  #  LabJackBeamSplitters(handle,'down')
  #  LabJackLights(handle,'on',duty_cycle_Left = 0.5, duty_cycle_Right=0.1); time.sleep(1)   
   # LabJackLights(handle,'off')
    # LabJack_Vbank(handle, 1)
    # tt = 0.1
    # for i in range(75):
    #     LabJackSpectrometerShutter(handle,'open')
    #     time.sleep(tt)
    #     LabJackSpectrometerShutter(handle,'closed')
    #     time.sleep(tt)
    #LabJack_read_Vbias_PMT(handle,V2write = [475,625],direction='write')
    aa = LabJack_Vbias_PMT(handle,direction='read')
    #aa = LabJack_Vbank(handle,[],direction = 'read')
    print(aa)
   # LabJackDirectMirrors(handle,'up')
#    time.sleep(0.2)
#    LabJackDirectMirrors(handle,'up')
  #   # LabJackSpectrometerShutter(handle,'closed')
 #   LabJackBeamSplitters(handle,'up')
  #  LabJackDirectMirrors(handle,'up')
  #   # time.sleep(1.0)
  #   # LabJackDirectMirrors(handle,'down')
  # #  LabJackSpectrometerShutter(handle,'open')
  #   # time.sleep(1.0)
  #   LabJackLights(handle,'off')

 #   LabJackSpectrometerShutter(handle,'open')

    # Close handle
 #   ljm.close(handle)

    