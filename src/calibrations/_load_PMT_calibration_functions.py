"""
Created on Friday, Sep 2022

@author: Zack Geballe

Functions to load PMT calibrations
- W lamp calibrations
- wavelength calibrations

"""

import numpy as np
import warnings
import os.path
import json
import pdb # For debugging
from scipy import interpolate 

from analyze._process_functions_general import sampleInfo, fileInfo, JouleHeatingProcessingOptions, timeLimitOptions, load_metadata
from analyze._process_Picoscope_functions import PicoScopeFileOptions, loadPicoScopeDataJSON
from analyze._process_PMT_functions import PMT_options, PMTempFile, n_independent_voltages, error_estimate_average_voltage

def load_base_folder():
    base_folder_ordered_list = [
    "E:\\PMT Analyze\\outputs\\",
    "E:\\PMT\\outputs",
    "C:\\Users\\LabUserR129\\Desktop\\PMT Temperature Table\\outputs\\",
    "/Users/zgeballe/Google Drive/Shared drives/PMT Temperature Table/outputs/",
    "/Users/jyang/Library/CloudStorage/GoogleDrive-jyang@carnegiescience.edu/Shared drives/PMT Temperature Table/outputs/",
    "/Users/fmiozzi-ferrini_1/Library/CloudStorage/GoogleDrive-fmiozzi-ferrini@carnegiescience.edu/Shared drives/PMT Temperature Table/outputs/"
    ]
    for base_folder in base_folder_ordered_list:
        if os.path.exists(base_folder):
            return(base_folder)
    raise Exception('No folder in list exists.')

def load_folder_2022():
    bb = load_base_folder()
    raw_folder = bb + 'Wlamp/'
    processed_folder = bb + 'Wlamp_processed/'
    return(raw_folder, processed_folder)


class PMT_calibrations:
	def __init__(self,
		Wlamp = [],
		wavelength = []): 
		self.Wlamp = Wlamp 
		self.wavelength = wavelength

class cal_side:
	def __init__(self,
		Left = [],
		Right = [],
		):
		self.Left = Left
		self.Right = Right 

class processed_Wlamp:
    def __init__(self,
    	V_average = [1]*7, #V
        dV_average = [0]*7, #V
    	folder='',
    	fnameRaw = '', 
    	side = 'Left', 
    	temperature = [], #K
    	emissivity = 1,
    	Vbias_PMT = 0,
    	aperture_diameter = 8, #mm
    	focusing_lens_fLength = 200,#mm
    	objective_lens_mag = 20,
    	material ='W',
    	current = 0, #A
    	):
        self.V_average = V_average
        self.dV_average = dV_average
        self.folder = folder
        self.fnameRaw = fnameRaw
        self.side = side
        if temperature == []:
            raise Exception('A value is needed for temperature of Wlamp calibration file')
        self.temperature = temperature
        self.emissivity = emissivity
        self.Vbias_PMT = Vbias_PMT 
        self.aperture_diameter = aperture_diameter
        self.focusing_lens_fLength = focusing_lens_fLength
        self.objective_lens_mag = objective_lens_mag
        self.material = material
        self.current = current

class Dict2Class(object):
    def __init__(self, my_dict):
        for key in my_dict:
            setattr(self,key,my_dict[key])

class processed_wavelengths():
    def __init__(self,  wvCal2interp, AllChans = np.r_[0:7]):
        self.AllChans = AllChans
        ### Wavelength calibration
        f1 = interpolate.interp1d(wvCal2interp[0], wvCal2interp[1], fill_value='extrapolate')
        self.wavelengths = f1(AllChans)

def make_Wlamp_calibration(file_options,processed_folder):
    fileI = file_options.fileI
    metadata = load_metadata(fileI)
    # import pdb; pdb.set_trace()
    BBs = [file_options.LeftPMTBoolean, file_options.RightPMTBoolean]
    PMTempFiles = [file_options.LeftPMT, file_options.RightPMT]
    sides = ['Left','Right']
    for BB, PMTempFile, side, iSide in zip(BBs, PMTempFiles, sides, [0,1]):
        if BB:
            fname = '%s_%sPMT.json' % (fileI.fnameRaw, side)
            jData = loadPicoScopeDataJSON(fileI.folder, fname)
            if PMTempFile.PlanckFitWhenNoPlateau_trange == []:
                ii = np.r_[0:len(jData.time)]
            else:
                t1,t2 = PMTempFile.PlanckFitWhenNoPlateau_trange
                ii = np.where((t1< jData.time) & (jData.time<t2))[0]
            V_average = list(np.mean(jData.VrepAvg[:][:,ii], axis = 1))
            print('V_average',V_average)
            dV_average = list(error_estimate_average_voltage(jData,ii))
            print('dV/V =  ', np.array(dV_average)/np.array(V_average))
            # Load calibration temperature if not yet specified
            if PMTempFile.calibration_temperature == []:
                if hasattr(metadata,'T_calibration'): ## Pre Oct 15, 2022
                    PMTempFile.calibration_temperature = metadata.T_calibration
                else:
                    PMTempFile.calibration_temperature = metadata.T2mark
            if PMTempFile.edgeCh_shows_ground_loop_Boolean:
                V_average = list(V_average - V_average[0])
            Wlamp2save = processed_Wlamp(V_average = V_average,
                dV_average = dV_average,
                folder = fileI.folder,
				fnameRaw = fileI.fnameRaw,side = side, 
				temperature = PMTempFile.calibration_temperature,
				emissivity = PMTempFile.calibration_emissivity,
				Vbias_PMT = jData.Vbias_PMT_LeftRight[iSide],
				)
            if fileI.metadata_by_hand == []:
            	Wlamp2save.aperture_diameter = metadata.aperture_diameter
            	Wlamp2save.focusing_lens_fLength = metadata.focusing_lens_fLength
            	Wlamp2save.objective_lens_mag = metadata.objective_lens_mag
            else:
                print('WARNING in _load_PMT_calibration_functions: metadata empty')
            list_of_dicts = [Wlamp2save]
            data = {}  
            for dd in  list_of_dicts:
                data2add = dd.__dict__
                data = {**data,**data2add}
            f2save = '%s_WlampAverage_%s.json' % (fileI.fnameRaw,side)
            with open(processed_folder+f2save, 'w') as write_file:
                json.dump(data, write_file)
            print('V_average',V_average)
            print('Saved',f2save)
    return()

def load_Wlamp_calibrations(file_options_LeftRight,
						processed_folder,
						always_make_new_Vaverage_file=False):
	#Try to load each side from averageV file, then from raw data
	aa = []
	for file_options, side in zip(file_options_LeftRight, ['Left','Right']):
		f2load = '%s_WlampAverage_%s.json' % (file_options.fileI.fnameRaw,side)
		if always_make_new_Vaverage_file or not(os.path.exists(processed_folder+f2load)):
			make_Wlamp_calibration(file_options,processed_folder)
		ff = open(processed_folder + f2load)
		print('Loading file %s' % f2load)  	
		data = json.load(ff)
		aa.append(Dict2Class(data))

	#print('len',len(aa))
	#print(aa)
	Wlamp_calibrations = cal_side(Left = aa[0], Right=aa[1])
	return(Wlamp_calibrations)

if __name__ == "__main__":
	if 1:
		# Load 
		## Radiance ###
	    T_Ribbon_PS16 = 2692#+700
	    T_mini_lamp = 2255
	    T_melt_Ir = 2719
	    T_mini_coil = 2518 #2.5 A
	    T_mini_coil = 2317 #2.1 A
	  #  T_mini_coil = 1688 #1.7 A
	    
	    folder =  load_folder_2022()

	    T = T_mini_coil
	    em = 1
	    WWL = PicoScopeFileOptions(
	        fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),folder=folder,date='2022-9-15', 
	                         file_number=52), 
	                        # 43 no aperture, 46 aperture, 200 mm
	                        # 52-54 no aperture, 55-57 aperture, 400 mm
	        LeftPMT= PMTempFile(folder,calibration_temperature = T, calibration_emissivity = em,
	        	PlanckFitWhenNoPlateau_trange = []), 
	        RightPMTBoolean = False,
	        #RightPMT= PMTempFile(folder,calibration_temperature = T, calibration_emissivity = em)
	        )
	    WWR = PicoScopeFileOptions(
	        fileI = fileInfo(sampleInfo(DAC_name = 'W-mini-coil'),folder=folder,date='2022-9-15', 
	                         file_number=1), 
	                        # 23 no aperture, 30 aperture, 200 mm
	                        # 1,4 no aperture, 2,3 aperture, 400 mm
	        LeftPMTBoolean = False,
	       # LeftPMT= PMTempFile(folder,calibration_temperature = T, calibration_emissivity = em), 
	        RightPMT= PMTempFile(folder,calibration_temperature = T, calibration_emissivity = em,
	        	PlanckFitWhenNoPlateau_trange = []),
	        )

	    list2process = [WWL, WWR] 
	    make_Wlamp_calibration(list2process)

