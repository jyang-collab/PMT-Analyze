from analyze._process_functions_general import  sampleInfo, fileInfo, metadata_by_hand, check_if_folders_exist
from analyze._process_Picoscope_functions import PicoScopeFileOptions
from analyze._process_PMT_functions import PMTempFile

from ._load_PMT_calibration_functions import load_Wlamp_calibrations, cal_side, processed_wavelengths, load_folder_2022

    
def load_Wlamp_calibrations_2022_4_6():
    T_coil = 3187
    TT = T_coil
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    file_options_Left = PicoScopeFileOptions(
                fileI = fileInfo(sampleInfo(DAC_name = 'W-coil_lamp'),file_number = 32,folder=raw_folder,date='2022-4-6', metadata_by_hand = metadata_by_hand()), 
                LeftPMTBoolean = True, RightPMTBoolean = False,
                LeftPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions( # file 001 or 002
                fileI = fileInfo(sampleInfo(DAC_name = 'W-coil_lamp'),file_number = 10,folder=raw_folder,date='2022-4-6', metadata_by_hand = metadata_by_hand()), 
                LeftPMTBoolean = False, RightPMTBoolean = True,
                RightPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
   
    # I originally used file_number = 12
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,
                                   always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2022_4_18():
    T_coil = 3187
    TT = T_coil
    #     f1 = "2022-3-4_W-coil-lamp_011_RightPMT.json"
    # f1 = "2022-4-6_W-coil_lamp_012_RightPMT.json"
    # f1 = "2022-4-12_W-coil-lamp_005_RightPMT.json"
    # f1 = "2022-4-18_W-coil-lamp_006_RightPMT.json" #475 V
    # WR = PMTempFile(calibrationFolder,f1,
    #                 side='Right', calibration_temperature = T_coil, calibration_emissivity=calEm)
    # f2 = "2022-4-6_W-coil_lamp_050_LeftPMT.json"
    # f2 = "2022-4-12_W-coil-lamp_014_LeftPMT.json" 
    # f2 = "2022-4-18_W-coil-lamp_004_LeftPMT.json"  #450 V
    # WL = PMTempFile(calibrationFolder,f2,
    #                 side='Left',calibration_temperature=T_coil,calibration_emissivity = calEm)

    # f3 = "2022-4-12_stump1_030_LeftPMT.json"
    # gLoopL = PMTempFile(dataFolder,f3,side='Left')
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    file_options_Left = PicoScopeFileOptions(
				fileI = fileInfo(sampleInfo(DAC_name = 'W-coil-lamp'),file_number = 4,folder=raw_folder,date='2022-4-18', metadata_by_hand = metadata_by_hand()), 
				LeftPMTBoolean = True, RightPMTBoolean = False,
				LeftPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions( # file 001 or 002
				fileI = fileInfo(sampleInfo(DAC_name = 'W-coil-lamp'),file_number = 6,folder=raw_folder,date='2022-4-18', metadata_by_hand = metadata_by_hand()), 
				LeftPMTBoolean = False, RightPMTBoolean = True,
				RightPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,
                                   always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2022_4_25():
  #  T_Ribbon_PS16 = 2692 #Literature value
    T_Ribbon_PS16 = 2635 #Bootstrap value from Dec 2022
    TT = T_Ribbon_PS16
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    file_options_Left = PicoScopeFileOptions(
				fileI = fileInfo(sampleInfo(DAC_name = 'W-ribbon-lamp'),file_number = 27,folder=raw_folder,date='2022-4-25', metadata_by_hand = metadata_by_hand()), 
				LeftPMTBoolean = True, RightPMTBoolean = False,
				LeftPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions( # file 001 or 002
				fileI = fileInfo(sampleInfo(DAC_name = 'W-ribbon-lamp'),file_number = 12,folder=raw_folder,date='2022-4-25', metadata_by_hand = metadata_by_hand()), 
				LeftPMTBoolean = False, RightPMTBoolean = True,
				RightPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder,
                                   always_make_new_Vaverage_file=True))

def load_Wlamp_calibrations_2022_6_6():
    T_Ribbon_PS16 = 2692 #Literature value
    # T_Ribbon_PS16 = 2635 #Bootstrap value from Dec 2022
    TT = T_Ribbon_PS16
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    file_options_Left = PicoScopeFileOptions(
    			fileI = fileInfo(sampleInfo(DAC_name = 'W-ribbon-lamp'),file_number = 27,folder=raw_folder,date='2022-4-25', metadata_by_hand = metadata_by_hand()), 
    			LeftPMTBoolean = True, RightPMTBoolean = False,
    			LeftPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions( # file 001 or 002
    			fileI = fileInfo(sampleInfo(DAC_name = 'W-ribbon-lamp'),file_number = 1,folder=raw_folder,date='2022-6-6', metadata_by_hand = metadata_by_hand()), 
    			LeftPMTBoolean = False, RightPMTBoolean = True,
    			RightPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder))    

def load_W_ribbon_2022_7_13():
    T_Ribbon_PS16 = 2692 #Literature value
    # T_Ribbon_PS16 = 2635 #Bootstrap value from Dec 2022
    TT = T_Ribbon_PS16
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    file_options_Left = PicoScopeFileOptions(
                fileI = fileInfo(sampleInfo(DAC_name = 'W-ribbon-lamp'),file_number = 27,folder=raw_folder,date='2022-4-25', metadata_by_hand = metadata_by_hand()), 
                LeftPMTBoolean = True, RightPMTBoolean = False,
                LeftPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    file_options_Right = PicoScopeFileOptions( # file 001 or 002
                fileI = fileInfo(sampleInfo(DAC_name = 'W-ribbon-lamp'),file_number = 7,folder=raw_folder,date='2022-7-13', metadata_by_hand = metadata_by_hand()), 
                LeftPMTBoolean = False, RightPMTBoolean = True,
                RightPMT = PMTempFile(raw_folder,calibration_temperature = TT, calibration_emissivity = 1))
    return(load_Wlamp_calibrations([file_options_Right,file_options_Right],processed_folder))    


def load_W_mini_lamp_2022_7_21(calibration_temperature=2255):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'

    file_options_Left = PicoScopeFileOptions(
        fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-lamp'), file_number = 10, folder = raw_folder,date = '2022-8-4',metadata_by_hand = metadata_by_hand()),
            LeftPMTBoolean = True,RightPMTBoolean = False,
            LeftPMT = PMTempFile(raw_folder, calibration_temperature = calibration_temperature, calibration_emissivity=1))

    file_options_Right = PicoScopeFileOptions( # I used 007 all summer, but 005 is better b.c. of saturation, and matches Aug 4 calibration 
                fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-lamp'),file_number = 5,folder=raw_folder,date='2022-7-21', metadata_by_hand = metadata_by_hand()), 
                LeftPMTBoolean = False, RightPMTBoolean = True,
                RightPMT = PMTempFile(raw_folder,calibration_temperature = calibration_temperature, calibration_emissivity = 1))
    # Ribbon lamp RighPMT 001-004 are all at 16 mV
    # Mini-coil lamp RightPMT 001 peaks at 20 mV
    return(load_Wlamp_calibrations([file_options_Left,file_options_Right],processed_folder)) 



def load_Wlamp_calibrations_2022_8_4(calibration_temperature=2255):
    raw_folder, processed_folder = load_folder_2022()
    raw_folder += 'Before_2022Oct20/'
    check_if_folders_exist([raw_folder,processed_folder])
    # I used 010 all summer and fall, but 005 looks better, and is identical
    EachPMT = PMTempFile(raw_folder, calibration_temperature = calibration_temperature, calibration_emissivity=1)
    file_opts = PicoScopeFileOptions(
        fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-lamp'), file_number = 5, folder = raw_folder,date = '2022-8-4',metadata_by_hand = metadata_by_hand()),
            LeftPMT = EachPMT,
            RightPMT = EachPMT)
    return(load_Wlamp_calibrations([file_opts,file_opts],processed_folder)) 


def load_wavelength_calibrations_2022_4():
    ## Wavelength ####
    LL = [[1, 6], [7.711e-07, 5.658e-07]] #12 mm
    RR =  [[1, 6],[8.161e-07, 3.832e-07]] # Apr 22, 2022


    return(cal_side(Left = processed_wavelengths(LL), Right=processed_wavelengths(RR)))

if __name__ == "__main__":


	load_Wlamp_calibrations_2022_9_15()
