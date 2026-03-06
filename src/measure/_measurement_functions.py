"""
Created on Fri Oct 15 16:48:15 2021

@author: Zack Geballe

Classes used in pulsed Joule heating measurements, and calibrations of the PMT Table.

"""
import numpy as np
import matplotlib.pyplot as plt
import time
import sys

from measure._PulseGen4PMT import PulseGen_settings
from analyze._process_functions_general import fileInfo, rainbow4plotting


##############
# MOVED FROM _measurements.py and _PicoScope4PMT ##
##############

def identify_side4calibration(settings):
    if settings.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[0] and not(settings.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[1]):
        side2cal = 'Left'
    elif settings.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[1] and not(settings.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[0]):
        side2cal = 'Right'
    else:
        tt = 'Must calibrate Left or Right only by setting to True exactly one of the following: '
        tt += '\n settings.experiment.LeftPMTBoolean or .RightPMTBoolean.'
        raise Exception(tt)
        return()
    return(side2cal)

def make_fname_spectrometer_calibration(settings,wSource):
    settings.file = fileInfo(sample=settings.sample, folder = settings.file.folder, date = settings.file.date,
                             file_number = int(wSource*1e9))
    return()

##############
##############


def change_file_number(settings, delta_file_number = 1):
     settings.file = fileInfo(sample=settings.sample, folder = settings.file.folder,
                              file_number = settings.file.file_number + delta_file_number,
                              date=settings.file.date)
     return(settings)

class experiment_settings:
    def __init__(self,
                 pulse_Boolean  = True,
                 PulseGen = [],
                 PulseAmp = [],
                 PMTs = [],
                 oscilloscopes = [],
                 optics_and_lighting = [],
                 photos = [],
                 other = [],
                 ):
        self.pulse_Boolean  = pulse_Boolean
        self.PulseGen = PulseGen
        self.PulseAmp = PulseAmp
        self.PMTs = PMTs
        self.oscilloscopes = oscilloscopes
        self.optics_and_lighting = optics_and_lighting 
        self.photos = photos
        self.other = other

        self.oscilloscopes.nReps4scope = calc_nReps4scope(PulseGen)
        if oscilloscopes.scopeMaxTime == []:
            self.oscilloscopes.scopeMaxTime = PulseGen.pulse_duration*2

        # Change Pulse Generator settings to honor max_exposureTimeHeat for photos
        # self.PulseGen.camera_exposure_time = np.min((PulseGen.camera_exposure_time,photos.max_exposureTimeHeat)) # seconds
        # self.PulseGen.camera_extra_delay_time = photos.extra_delay_time #seconds
        # if PulseGen.pulse_frequency < 0.5:
        #     raise Exception('pulse_frequency < 1 Hz causes FLIR timeout problem.')
        # if not(other.override_dutyCycle_error):
        #     if PulseGen.pulse_duration > 0.5/PulseGen.pulse_frequency:
        #         raise Exception('Duty cycle > 50%. Change pulse_duration or pulse_frequency.')
        #     if self.oscilloscopes.scopeMaxTime > 0.5/PulseGen.pulse_frequency:
        #         raise Exception('Scope time > 0.5/pulse_frequency. Change scopeMaxTime or pulse_frequency.')
        
        if PulseGen !=  []:
            self.PulseGen = calculate_PulseGen_settings(self)
        
def calculate_PulseGen_settings(ee):
    # Change Pulse Generator settings to honor max_exposureTimeHeat for photos
    ee.PulseGen.camera_exposure_time = np.min((ee.PulseGen.camera_exposure_time,ee.photos.max_exposureTimeHeat)) # seconds
    ee.PulseGen.camera_extra_delay_time = ee.photos.extra_delay_time #seconds
    if ee.PulseGen.camera_exposure_time > 1:
        raise Exception('Camera exposure time > 1 s causes problems')
#        raise Exception('pulse_frequency < 1 Hz causes FLIR timeout problem.')
    if not(ee.other.override_dutyCycle_error):
        if ee.PulseGen.pulse_duration > 0.5/ee.PulseGen.pulse_frequency:
            raise Exception('Duty cycle > 50%. Change pulse_duration or pulse_frequency.')
        if ee.oscilloscopes.scopeMaxTime > 0.5/ee.PulseGen.pulse_frequency and (ee.PulseGen.nHeatingReps > 1 or ee.PulseGen.nRepsBknd_pulseOff >1):
            raise Exception('Scope time > 0.5/pulse_frequency. Change scopeMaxTime or pulse_frequency.')
    return(ee.PulseGen)


class PulseAmp_settings:
    def __init__(self, 
                 set_Vbank_Boolean = True, 
                 Vbank_power_supply_name  = 'Keithley', #XANTREX or Keithley
                 Vbank_write = 3,
                 Vbank_read = [],
                 lowV_measurement_Boolean = False,
                 Vbank_lowV = 2, 
                 extra_Rbuffer = 3,
                 PulseAmp_name = 'black-2022', 
                 PearsonProbeModelNumber = 411,
                 percentChange_Vbank4Loop = 2,
                 attenuation_Iprobe_dB = 0,
                 parallel_path_resistance = 0, #Ohms
                 ):
        self.set_Vbank_Boolean = set_Vbank_Boolean
        self.Vbank_power_supply_name = Vbank_power_supply_name  
        self.Vbank_write = Vbank_write
        self.Vbank_read =Vbank_read
        self.lowV_measurement_Boolean = lowV_measurement_Boolean
        self.Vbank_lowV = Vbank_lowV
        self.extra_Rbuffer = extra_Rbuffer #extra buffer resistance outside of PulseAmp box
        self.PulseAmp_name = PulseAmp_name
        if PulseAmp_name =='black-2022':
            inside_Rbuffer = 1.0
        self.Rbuffer = extra_Rbuffer+inside_Rbuffer
        self.PearsonProbeModelNumber = PearsonProbeModelNumber
        self.percentChange_Vbank4Loop = percentChange_Vbank4Loop
        self.attenuation_Iprobe_dB = attenuation_Iprobe_dB 
        self.parallel_path_resistance = parallel_path_resistance
    
class optics_and_lighting_settings:
    def __init__(self, 
                 whiteLightDutyCycleMatrix = [[
                     [0.25, 0.1],  #Refl, Trans Direct Left
                     [0.4, 0.5],   #Refl, Trans Pinhole Left
                     ],  
                    [[0.3, 0.3],   #Refl, Trans Direct Right
                     [0.4, 0.2]],  #Refl, Trans Pinhole Right
                    ],
         #        whiteLightTransmission_ratio_list = [1],
                 whiteLightReflection_ratio_list = [1],
                 whiteLight_ratio_doubleList_ReflTrans = [[1,1]],
                 grating_gPerMM = 150,
                 ThorLabsMotorPosition = 10, #mm
                 objective_lens_mag = 20,
                 focusing_lens_fLength = 200, #mm
                 aperture_diameter = 8, #mm
                 filter_OD = 0,
                 extra_focal_distance_microns = 0,
                 sample_Z_CCW_microns = 0,
                 ):
        self.whiteLightDutyCycleMatrix = whiteLightDutyCycleMatrix
   #     self.whiteLightTransmission_ratio_list = whiteLightTransmission_ratio_list
        self.whiteLightReflection_ratio_list = whiteLightReflection_ratio_list
        self.whiteLight_ratio_doubleList_ReflTrans = whiteLight_ratio_doubleList_ReflTrans
        self.grating_gPerMM = grating_gPerMM
        self.ThorLabsMotorPosition  = ThorLabsMotorPosition 
        self.objective_lens_mag = objective_lens_mag
        self.focusing_lens_fLength = focusing_lens_fLength
        self.aperture_diameter = aperture_diameter
        self.filter_OD = filter_OD
        self.extra_focal_distance_microns = extra_focal_distance_microns
        self.sample_Z_CCW_microns = sample_Z_CCW_microns
        # Constant settings in September 2022
        self.DAC_stage_description = 'Newport 562 Series'
        self.LeftSpectrtometerName = 'Holospec',
        self.LeftSpectrtometerMotorPosition = 12, #mm
        self.RightSpectrometerMotorPosition = 600, #nm
        self.RightSpectormeterGratingGroovesPerMM = '150',
        self.RightSpectrometerName = 'Acton',
        self.objective_lens_name = '20x NIR Mitutoyo',
        self.light_name = 'Amol LED',
        self.lighting_BS = '45-55 pellicle'
        self.non_moving_BSs = 'two 90-10 BS cubes'
        self.lens_to_Direct_camera = '200mm achromat'
        self.lens_to_Pinhole_camera = '200mm achromat'
        self.shutters = 'ThorLabs SH05'
        self.LeftPMT_description = '32-channel Hamamatsu shorted in sets of five'
        self.RightPMT_description = '32-channel Hamamatsu shorted in sets of four'
        self.DirectCamera_description = '1.6 MP BlackFly, ethernet'
        self.PinholeCamera_description = '1.6 MP BlackFly, USB3'
        self.LabJack_description = 'T4'

class PMT_settings:
    def __init__(self,
                 set_Vbias_PMT_Boolean = True,
                 Vbias_PMT_LeftRight = [700, 700], #negative volts
                 relays_faster_fastest_Boolean = [False,False],
                  ):
        self.set_Vbias_PMT_Boolean = set_Vbias_PMT_Boolean 
        self.Vbias_PMT_LeftRight = Vbias_PMT_LeftRight            
        self.relays_faster_fastest_Boolean = relays_faster_fastest_Boolean
        if all(relays_faster_fastest_Boolean):
            raise Exception('In Feb 2023, the relays were built for zero or one set to be ON. I.e. ``regular'', ``faster',' or ``fastest'' setting.')
        
class oscilloscope_settings:
    def __init__(self, 
                 collect_oscilloscope_data = True,
                 PMTBoolean_Left_Right = [True,True],
                 VrangesElectrical = [5,5,10,10],
                 VrangesPMT_Left_Right = [[0.01]*7,
                                     [0.01]*7,
                                     [0.01]*7],
                 scopeMaxTime = [], nTimePoints = 1e3,
                 attenuation_Iprobe_dB = 0, #dB
                 save_each_heating_rep_Boolean = False,
                 
                 ):
        self.collect_oscilloscope_data = collect_oscilloscope_data
        ## 
        self.PMTBoolean_Left_Right_SecondRight = [*PMTBoolean_Left_Right,False]
        self.VrangesPMT_Left_Right_SecondRight = list([*VrangesPMT_Left_Right, [1]*7])
        self.VrangesElectrical = VrangesElectrical
        self.scopeMaxTime4000Actual = []
        self.scopeMaxTime5000Actual = []
        self.nTimePoints = int(nTimePoints)
        self.attenuation_Iprobe_dB  = attenuation_Iprobe_dB 
        self.scopeMaxTime = scopeMaxTime
        self.save_each_heating_rep_Boolean = save_each_heating_rep_Boolean

        
class photo_settings:
    def __init__(self, 
                 collect_photos_bfh_Boolean = False,
                 collect_photos_afh_Boolean = True,
                 exposureTimeWhiteLight = [0.01, 0.1], #Direct, Pinhole       
                 exposure_time_ratio_list = [1], #Option to take multiple white light photos with different exposure times                      
                 cameraGainMatrix = [[0, 0], #dB White light Direct, Pinhole
                                     [0, 40]], #dB Heat Direct, Pinhole
                 photo_Booleans_matrix = [[1,1], # Direct Left, Right
                                   [1,1]], # Pinhole Left, Right
                 align_to_FLIR_Booleans_matrix = [[0,0],# Direct Left, Right
                                                  [1,1]], # Pinhole Left, Right
                max_exposureTimeHeat = 1,
                brighten_factor_heat = 1,
                n_stdev_above_mean_for_glow = 0.8,
                extra_delay_time = 0,
                ROI_xy_to_plot = [[0,1440],[0,1080]]
                ):
        self.collect_photos_bfh_Boolean = collect_photos_bfh_Boolean
        self.collect_photos_afh_Boolean = collect_photos_afh_Boolean
        self.exposureTimeWhiteLight = exposureTimeWhiteLight
        self.exposure_time_ratio_list = exposure_time_ratio_list 
        self.cameraGainMatrix = cameraGainMatrix
        self.photo_Booleans_matrix = photo_Booleans_matrix
        self.align_to_FLIR_Booleans_matrix = align_to_FLIR_Booleans_matrix
        self.max_exposureTimeHeat = max_exposureTimeHeat
        self.brighten_factor_heat = brighten_factor_heat
        self.n_stdev_above_mean_for_glow = n_stdev_above_mean_for_glow
        self.extra_delay_time =extra_delay_time
        self.ROI_xy_to_plot = ROI_xy_to_plot
      #  self.max_colorscale_heat = max_colorscale_heat
        if brighten_factor_heat <1:
            raise Exception('brighten_factor_heat must be greater than or equal to 1.')
        
class other_experiment_settings:
    def __init__(self,
                 PMT_relays_Boolean = False,
                 override_dutyCycle_error = False,    
                 scanBoolean = False,
                 nRepsPerScanPosition  = 1,
                 loop_many_Vbank_Boolean = False,
                 Vbank_list = [],
                 stop_when_glowing_Boolean = True,
                 disable_afh_Boolean = False,
                 ):
        self.PMT_relays_Boolean = PMT_relays_Boolean
        self.override_dutyCycle_error = override_dutyCycle_error
        self.scanBoolean = scanBoolean
        self.nRepsPerScanPosition = nRepsPerScanPosition
        self.loop_many_Vbank_Boolean = loop_many_Vbank_Boolean
        self.Vbank_list = Vbank_list
        self.override_dutyCycle_error=override_dutyCycle_error
        self.stop_when_glowing_Boolean = stop_when_glowing_Boolean
        self.disable_afh_Boolean = disable_afh_Boolean
        
def calc_nReps4scope(PulseGen):
    return(int(PulseGen.nHeatingReps+PulseGen.nRepsBknd_pulseOn+PulseGen.nRepsBknd_pulseOff))

def recalculate_nReps4scope(ee):
    ee.oscilloscopes.nReps4scope = calc_nReps4scope(ee.PulseGen)
    return()
    
def change_PulseGen_settings(ee,PulseGen):
    ee.PulseGen = PulseGen
    ee.scopeMaxTime = PulseGen.pulse_duration*2
    ee.oscilloscopes.nReps4scope = calc_nReps4scope(PulseGen)
    return()

class analysis_settings:    
    def __init__(self,analyze_T_Boolean = True, plot_raw_PicoScope = True):#,zeroPicoScopeBoolean = True):
        self.analyze_T_Boolean = analyze_T_Boolean
        self.plot_raw_PicoScope = plot_raw_PicoScope
      #  self.zeroPicoScopeBoolean = zeroPicoScopeBoolean
        

# SI units, unless otherwise noted.
class T_data:
    def __init__(self,time =[], Chs = [], t_f = [], Chs_f = [], t4T = [], Temperature = []):
        self.time = time #raw time data
        self.Chs = Chs #raw voltage data from all Channels measuring thermal emissions
        self.t_f = t_f #time, downsampled
        self.Chs_f = Chs_f #Channels, filtered and downsampled
        self.t4T = t4T #time for Temperature
        self.Temperature = Temperature 
                 
class P_data:
    def __init__(self, time = [], Chs = [], t4P = [], Pressure = []):
        self.time = time #raw time data
        self.Chs = Chs #raw voltage data from all Channels measuring pressure
        self.t_f = t_f #time, downsampled
        self.Chs_f = Chs_f #Channels, filtered and downsampled
        self.t4P = t4P #time for Pressure
        self.Pressure = Pressure #GPa
    
class E_data:
    def __init__(self, time = [], Chs = [],t4V = [], VV= [], II = [], pp = [], t4R = [], RR = []):
        self.time = time #raw time data
        self.Chs = Chs #raw voltage data from all Channels measuring electrical pulse
        self.t_f = t_f #time, downsampled
        self.Chs_f = Chs_f #Channels, filtered and downsampled
        self.t4V = t4V #time for voltage data
        self.VV = VV #Voltage, V
        self.II = II #Current, A
        self.pp = pp #power, J
        self.t4R = t4R #time for resistance data
        self.RR = RR #Resistance, Ohms
    
class I_data:
    def __init__(self, raw_image = []):
        self.raw_image = raw_image
    
class all_data:
    def __init__(self,EE, PP, TT):
        self.EE = EE
        self.PP = PP
        self.TT = TT
        

class all_settings:
    def __init__(self,experiment,sample,file,analysis = [],hardware_handles=[],Acton= []):
        self.experiment = experiment
        self.sample = sample
        self.file = file
        if analysis == []:
            aa = analysis_settings()
        else:
            self.analysis = analysis
            
        if experiment.PulseAmp.Vbank_power_supply_name  == 'Keithley':
            Keithley = True
        else:
            Keithley = False
        if hardware_handles == []:
            from measure._measurements import openHardware_storeHandles
            self.hardware_handles = openHardware_storeHandles(Keithley=Keithley)
        else:
            self.hardware_handles = hardware_handles
        if Acton == []:
            from measure._Acton4PMT import ActonSettings
            self.Acton = ActonSettings()
        else:
            self.Acton = Acton