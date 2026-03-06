"""
Created on Mon Nov  1 16:36:51 2021

@author: Zack Geballe

This file contains key functions and classes for analyzing PMT data.
"""
import pdb # For debugging

import string # for alphabet
import os
import shutil
import time
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import json
from matplotlib.patches import Polygon
from scipy.signal import savgol_filter #for smoothing before plot
from scipy import interpolate
from scipy.optimize import curve_fit
from matplotlib.ticker import (MultipleLocator, FormatStrFormatter,
                               AutoMinorLocator)
from scipy.ndimage import uniform_filter1d
from scipy.signal import savgol_filter

from EOS_and_XRD._EOS import EOS_table

def color_melt_freeze():
    # return(['deepskyblue','c'])
    return(['dodgerblue','c'])

def color_Planck_reg_smooth(n_datasets):
    if 0:#n_datasets == 1:
        return(['m','k'])
    else:        
        return(['lime','limegreen'])


def clear_folders_for_Zenodo(parent_folder):
    # Define the folder path
    folder_path = os.path.join(parent_folder, "most_recent_jsons")

    # Check if the folder exists
    if os.path.exists(folder_path):
        # If the folder exists, delete its contents
        for filename in os.listdir(folder_path):
            file_path = os.path.join(folder_path, filename)
            try:
                if os.path.isfile(file_path):
                    os.unlink(file_path)
            except Exception as e:
                print(f"Error deleting file {file_path}: {e}")
    else:
        # If the folder doesn't exist, create it
        os.makedirs(folder_path)
    return()

def copy_files_to_Zenodo_folders(parent_folder,fname, destination=None):
    # Define the folder path
    if destination == None:
        destination = parent_folder
    folder_path = os.path.join(destination, "most_recent_jsons")
    if os.path.isdir(folder_path):
        # Copy the file 'folder/file.json' to the empty folder
        # fname = '2023-1-29_Inconel2_TheMistake_051_processed.json'
        source_file = os.path.join(parent_folder, fname)
        destination_file = os.path.join(folder_path, fname)
        shutil.copy(source_file, destination_file)
    else:
        print('No metadata copied to %s, because folder does not exist' % folder_path)
    return()


def rainbow4plotting(nColors = 7):
    import matplotlib.cm as color_maker
    from cycler import cycler
    colors = color_maker.rainbow(np.linspace(1,0, nColors))
    #colors = color_maker.hot(np.linspace(0, 0.65, nColors))
    plt.rc('axes', prop_cycle=(cycler(color=colors)))
    colors =np.r_[colors,[[0,0,0,1]]]
    return(colors)

def check_if_folders_exist(folders):
    for ff in folders:
        if not(os.path.exists(ff)):
            raise Exception('The following folder does not exist: \n%s \nPerhaps you need to change base_folder in _load_PMT_calibration_functions.py' % ff)
    return()

def save_all_plots_as_one(folder):
    # # save all figures to a collective pdf
    import matplotlib.backends.backend_pdf
    name2save =  "plots.pdf"
    with matplotlib.backends.backend_pdf.PdfPages(folder+name2save) as pp:
        for n in plt.get_fignums():
            if not(is_fig_empty(plt.figure(n))):
                plt.figure(n).savefig(pp, format="pdf")
    print('Saved',name2save)
    print('open \"%s%s\"'%(folder,name2save))
    return()

def filter_timeseries(yy,n2filter,filter_type='savgol'):
    if filter_type == 'savgol':
        if n2filter > 1:
            aa = savgol_filter(yy,n2filter,2)
        else:
            print('Warning: not enough time resolution to filter')
            aa = yy
    elif filter_type == 'uniform': 
        aa = uniform_filter1d(yy, size=int(n2filter/2))
    else:
        raise Exception('type of time series filter not recognized. Please use \'savgol\' or \'uniform\'.')
    return(aa)

def date_summation(fname):
    year = int(fname[:4])
    if  fname[6] == '-':
        month = int(fname[5])
        if fname[8] == '_':
            day = int(fname[7:8])
        else:
            day = int(fname[7:9])
    else:
        month = int(fname[5:7])
        if fname[9] == '_':
            day = int(fname[8:9])
        else:
            day = int(fname[8:10])
    return(year+month/12+day/365)

def mark_T2mark(fileI, direction= 'horizontal',iSide = 0):
    T =  fileI.sample.T2mark
    if not(not T): # T != []
        TTmark = [T,T]
        Bmark = True
    else:
        Bmark = False
    T2 = fileI.sample.T2shade_LeftRight 
    if min(np.shape(T2)) > 0:# and T2.all(): # T != []
        if iSide == -1:
            T2 = np.mean(T,axis = 0) # average limits of shading range
        else:
            T2 = T2[iSide]
        TTshade = np.array([T2,T2])
        Bshade= True
    else:
        Bshade = False
    if direction == 'horizontal':
        xx = plt.gca().get_xlim()
        if Bmark: plt.plot(xx,TTmark,'k--',lw=1)
        # pdb.set_trace()
        if Bshade: plt.fill_between(xx,TTshade[:,0],TTshade[:,1],color='k',alpha = 0.3,edgecolor=None)
        plt.xlim(xx)
    elif direction == 'vertical':
        yy = plt.gca().get_ylim()
        if Bmark: plt.plot(TTmark,yy,'k--',lw=1)
        if Bshade: plt.fill_between(TTshade[0,:],[yy[0],yy[0]],[yy[1],yy[1]],color='k',alpha = 0.3,edgecolor=None)
        plt.ylim(yy)
    return()

def mark_R2mark(fileI,direction= 'horizontal',iSide = 0):
    R = fileI.sample.R2mark
    if not( not R): # R != []
        RRmark = [R,R]
        Bmark = True 
    else:
        Bmark = False
    R = fileI.sample.R2shade
    if not(not R):
        RRshade = np.array([R,R])  
        Bshade = True 
    else:
        Bshade = False
    if direction == 'horizontal':
        xx = plt.gca().get_xlim()
        if Bmark: plt.plot(xx,RRmark,'k--',lw=1)
        if Bshade: plt.fill_between(xx,RRshade[:,0],RRshade[:,1],color='k',alpha = 0.3,edgecolor=None)
        plt.xlim(xx)
    elif direction == 'vertical':
        yy = plt.gca().get_ylim()
        if Bmark: plt.plot(RRmark,yy,'k--',lw=1)
        if Bshade: plt.fill_between(RRshade[0,:],[yy[0],yy[0]],[yy[1],yy[1]],color='k',alpha = 0.3,edgecolor=None)
        plt.ylim(yy)
    return()

def is_fig_empty(figure): #to check if a figure is empty
    contained_artists = figure.get_children()
    return len(contained_artists) <= 1

def auto_mark_T_and_R(gsFig,fileI):
    if plt.fignum_exists(gsFig.figN):
        if not(is_fig_empty(plt.figure(gsFig.figN))):
            ii = 0
            for ii in np.r_[0:gsFig.nAxes]:
                ax = gsFig.axes[ii]
                # print(gsFig.__dict__)
                iSide = gsFig.iSide2plot[ii] #-1 means average of both sides
                xlabel = ax.get_xlabel() 
                ylabel = ax.get_ylabel() 
                # plt.show()
                plt.axes(ax)
                if xlabel == 'Temperature (K)':
                    mark_T2mark(fileI,direction='vertical',iSide=iSide)
                    # print('marking vertical line in plot vs', ylabel)
                if xlabel[:10] == 'Resistance':
                    mark_R2mark(fileI,direction='vertical',iSide=iSide)
                if ylabel == 'Temperature (K)':
                    # print('marking horizontal line in plot vs', xlabel)
                    mark_T2mark(fileI,direction='horizontal',iSide=iSide)
                if ylabel[:10] == 'Resistance':
                    mark_R2mark(fileI,direction='horizontal',iSide=iSide)
    return()

def r_300K_for_reduction(pressure):
    EOS_info = EOS_table('Fe',print_log=False,min_VbyV0 = 0.3)#,print_log=False)
    f_EOS = interpolate.interp1d(EOS_info.pressure, EOS_info.density_kg_m3, kind='linear')
    VbyV0 = f_EOS(0)/f_EOS(pressure)
    FF = [5.26e-9, 1.24, -3.21] # Preferred, assuming isotropic decompression page 90 of Gomi
    # FF = [6.51e-9, 1.21, -2.85] # Max, assuming pure radial expansion upon decompression
    # FF = [3.65e-9, 1.30, -4.06] # Min, assuming pure axial expansion upon decompression
    # pdb.set_trace()
    return(FF[0] * (FF[1] - VbyV0)**FF[2]) # Gomi eq 9

class JouleHeatingProcessingOptions:
    def __init__(self, timeLimits = [], processPMT_Boolean = True, processE_Boolean = False, processPMTvsE_Boolean = False,\
                 processRuby_Boolean = False, process_photos_Boolean = False,
                 PMT = [], E = [], PMTvsE = [], calorimetry= [], sample = [], E_circuit = [], photo = [],
                 autoAnalysisBoolean = False, image = [],color_scheme = None):
        self.timeLimits = timeLimits
        self.processPMT_Boolean = processPMT_Boolean
        self.processE_Boolean = processE_Boolean
        self.processPMTvsE_Boolean = processPMTvsE_Boolean 
        self.processRuby_Boolean = processRuby_Boolean
        self.process_photos_Boolean = process_photos_Boolean
        self.PMT = PMT
        self.E = E
        self.PMTvsE = PMTvsE
        self.calorimetry = calorimetry
        self.sample = sample
        self.E_circuit = E_circuit
        self.photo = photo
        self.autoAnalysisBoolean = autoAnalysisBoolean
        self.image= image
        self.color_scheme = color_scheme
        if processPMTvsE_Boolean:
            if not(processE_Boolean):
                raise Exception('Cannot process PMT vs. E without processing E.')
            if not(processPMT_Boolean):
                raise Exception('Cannot process PMT vs. E without processing PMT')
            else:
                if not(PMT.OneColorPyrometry):
                    raise Exception('Cannot process PMT vs. E without OneColorPyrometry')
                

class timeLimitOptions:
    def __init__(self,t_limits4plot = [None,None],t_limits4resistance= [0, 10e-6],
        nTimeSegmentsForSmoothing=20,timescale4plot  = 1e-6,normalize_Boolean = True,
        filter_type = 'savgol'):
        # for aa in [t_limits4plot,t_limits4resistance]:
        #     if aa == []:
        if t_limits4plot == []: t_limits4plot = [None,None]
        self.t_limits4plot = np.array(t_limits4plot)
        self.t_limits4resistance = t_limits4resistance
        self.nTimeSegmentsForSmoothing = nTimeSegmentsForSmoothing
        self.timescale4plot = timescale4plot
        self.normalize_Boolean = normalize_Boolean 
        self.filter_type = filter_type
        if timescale4plot == 1e-6:
            self.timeUnits = '$\mu$s'
            self.timeUnits4printing = 'us'
        elif timescale4plot == 1e-3:
            self.timeUnits = 'ms'
            self.timeUnits4printing = 'ms'
        else:
            raise Exception('timescale4plot must be 1e-6 or 1e-3')
            
class sampleInfo:
    def __init__(self, DAC_name = '', 
            material = '', 
            pressure = 0,  
            thermal_pressure_Tmelt = 0,
            length=100e-6, 
            width=10e-6, 
            thickness=10e-6,
            thickness_mean = None,
            thickness_inv_mean = None,
            voltage_arm_width = None,
            VbyV0=1, 
            rho0=5e3, 
            molar_mass=56,
            rho_Keithley = 0,
            R_Keithley = 0,
            T2mark = '',
            T2shade_LeftRight  = [[],[]],
            R2mark = '',
            R2shade = [],
            ):
        self.DAC_name = DAC_name
        self.material = material
        self.pressure = pressure
        self.thermal_pressure_Tmelt = thermal_pressure_Tmelt
        self.length = length
        self.width = width 
        if thickness != None and thickness_mean == None and thickness_inv_mean == None:
            thickness_mean = thickness
            thickness_inv_mean = thickness
        self.thickness_mean = thickness_mean
        self.thickness_inv_mean = thickness_inv_mean
        if rho0 =='use_EOS':
            # import sys
            # sys.path.insert(1, '/Users/zgeballe/Documents/FE-modeling/pre-post-process_for_dac/src/EOS_and_XRD/')
            # from _EOS import EOS_table
            EOS_info = EOS_table(material,print_log=False)
            f_EOS = interpolate.interp1d(EOS_info.pressure, EOS_info.density_kg_m3, kind='linear')
            rho = int(f_EOS(pressure))
        else:
            rho = rho0/VbyV0 #kg/m3
        self.rho = rho
        self.volume = length*width*thickness_mean
        self.mass = rho*length*width*thickness_mean
        self.molar_mass = molar_mass
        self.AbyL_for_resisitivty = width*thickness_inv_mean/length
        self.rho_Keithley = 0
        self.R_Keithley = 0
        self.T2mark = T2mark
        self.T2shade_LeftRight = np.array(T2shade_LeftRight)
        self.R2mark = R2mark
        self.R2shade = np.array(R2shade)
        if rho_Keithley != 0 and R_Keithley != 0:
            raise Exception('Do not set both rho_Keithley and R_Keithley.')
        if rho_Keithley != 0:
            self.rho_Keithley = rho_Keithley
            self.R_Keithley = rho_Keithley/self.AbyL_for_resisitivty
        if R_Keithley != 0:
            self.rho_Keithley = R_Keithley*self.AbyL_for_resisitivty
            self.R_Keithley = R_Keithley
        self.Tm_literature = None
        if pressure == 0:
            if material == 'W':
                self.Tm_literature = 3695 #K
            if material == 'Re':
                self.Tm_literature = 3459 #K
            if material == 'Ta':
                self.Tm_literature = 3293 #K
            if material == 'Ir':
                self.Tm_literature = 2719 #K
            if material == 'Pt':
                self.Tm_literature = 2040 #K
            if material == 'Al2O3':
                self.Tm_literature = 2317 #K
            if material == 'Ti':
                self.Tm_literature = 1941 #K
            if material == 'Fe':
                self.Tm_literature = 1808 #K

class fileInfo:
    def __init__(self, sample, folder = '../outputs/', date = [], file_number = 1, metadata_by_hand = []):
        self.folder = folder
        self.sample = sample
        self.file_number = file_number
        # Date, time, filenames
        tt = time.localtime(time.time())
        self.creationTime = '%i:%.2i:%.2i' %(tt.tm_hour, tt.tm_min, tt.tm_sec)
        self.real_date = '%i-%i-%i' %(tt.tm_year, tt.tm_mon, tt.tm_mday)
        if date == []:
            self.date = self.real_date 
        else:
            self.date = date
        nn = number2string1000(file_number)
        #nn = '%.3i' % file_number
        self.fnameRaw = make_fnameRaw(self)
        # self.fnameProcessed  = '%s_%iGPa_%s_%s_%s_processed' % (sample.material,sample.pressure,self.date,sample.DAC_name,nn)
        self.fnameProcessed  = '%s_%s_%s_processed' % (self.date,sample.DAC_name,nn)
        self.fnameSequence = '%s_%iGPa_%s_%s' % (sample.material,sample.pressure,self.date,sample.DAC_name)
        self.fname_up_to = '%s_%iGPa_%s_%s_up-to-%s_' % (sample.material,sample.pressure,self.date,sample.DAC_name,nn)
      #  self.fnameSequence = '%s_%iGPa_%s_%s_%s_' % (sample.material,sample.pressure,self.date,sample.DAC_name,nn)
        self.metadata_by_hand = metadata_by_hand

def make_fnameRaw(fileI):
    nn = number2string1000(fileI.file_number)
   # nn = '%.3i' % file_number
    return('%s_%s_%s' % (fileI.date, fileI.sample.DAC_name, nn))

def load_metadata(fileI):
    # print(date_summation(fileI.fnameRaw)) 
    class Dict2Class(object):
        def __init__(self, my_dict):
            for key in my_dict:
                setattr(self,key,my_dict[key])
    if date_summation(fileI.fnameRaw) > 2022.775: # After Sept 9 2022
#    try:
        folder = fileI.folder
        fname = '%s_metadata.json' % (fileI.fnameRaw)  
        if not(os.path.exists(folder+fname)):
            print('WARNING in _process_functions_general.py \n%s not found in \n%s' % (fname, folder))
        filePath = folder+fname 
        ff = open(filePath)
        # Update date accessed
        modTime = os.stat(filePath).st_mtime
        access_time = time.mktime(time.localtime())
        os.utime(filePath, (access_time, modTime)) # access time, modification time
        data = json.load(ff)
        copy_files_to_Zenodo_folders(fileI.folder,fname)
        return(Dict2Class(data))
    else:
        fileI.metadata_by_hand = metadata_by_hand()
       # return(metadata_by_hand())
        return(fileI.metadata_by_hand)

class metadata_by_hand:
    def __init__(self,pulse_duration = 5e-6,
                 aperture_diameter = 8,
                 focusing_lens_fLength = 200,
                 objective_lens_mag = 20,
                 nHeatingReps = 1,
                 Vbias_PMT_LeftRight= [1000,1000],
                 pressure = 0,
                 ):
        self.pulse_duration = pulse_duration
        self.aperture_diameter = aperture_diameter
        self.focusing_lens_fLength = focusing_lens_fLength
        self.objective_lens_mag = objective_lens_mag
        self.nHeatingReps = nHeatingReps
        self.Vbias_PMT_LeftRight = Vbias_PMT_LeftRight
        self.pressure = pressure

def number2string1000(n):
    if isinstance(n,int)==False:
        raise Exception('n = %s, but must be an integer' %n)
    if n>1000 or n < 0:
        raise Exception('n must be positive and less than 1000')
    return('%.3i' % n)

class gsFig:
    def __init__(self,figN=0,figsize = (8,3),nrows=1,ncols=2,axes2skip = [],
                 left=0.1, right =0.95, bottom = 0.2, top = 0.8,wspace = 0.1, hspace=0.2,
                 minor_tick_Boolean_xy = [True,True],gridlines_Boolean = False,
                 label_subfigures_Boolean = True,iSide_matrix = ''):
        self.figN = figN
        self.fig = plt.figure(figN,figsize = figsize)
        plt.clf()
        aa = []
        iSide2plot = []
        gs = gridspec.GridSpec(nrows=nrows,ncols=ncols,left=left,
            bottom=bottom,right=right,top=top,wspace=wspace,hspace = hspace)
        # print('right',right)
        # quit()
        for i in np.r_[0:nrows]:
            for j in np.r_[0:ncols]:
                if not(int(i*ncols+j) in axes2skip):
                    aa.append(plt.subplot(gs[i,j]))
                    if iSide_matrix != '':
                        iSide2plot.append(iSide_matrix[i][j])
                    else:
                        iSide2plot.append(-1) # code for average
                    if minor_tick_Boolean_xy[0]:
                        aa[-1].xaxis.set_minor_locator(AutoMinorLocator(5))
                    if minor_tick_Boolean_xy[1]:
                        aa[-1].yaxis.set_minor_locator(AutoMinorLocator(5))
                    aa[-1].tick_params(which='both', width=1,direction='in',right='on',top='on')
                    if gridlines_Boolean:
                        aa[-1].grid(visible=True, which='both')
        if len(iSide2plot) != len(aa):
            print(len(iSide2plot),len(aa))
            raise Exception('len(iSide2plot) does not equal len(axes). Please check that dim(iSide_matrix) = nrows x ncols')
        self.iSide2plot = iSide2plot
        self.axes = aa
        self.nAxes = int(nrows*ncols-len(axes2skip))
        self.label_subfigures_Boolean  = label_subfigures_Boolean
        # plt.tick_params(direction = 'in', top = True, right = True)
        if label_subfigures_Boolean and not(nrows == 1 and ncols == 1):
            alphabet = list(string.ascii_lowercase)
            i = 0
            for ax in self.axes:
                ax.set_title('(%s)          ' % alphabet[i], loc='left',
                    horizontalalignment='right',fontsize=14)#,fontweight='bold')
                i += 1
        # if figN == 314:
        #     plt.xlabel('Pressure (GPa)')
        #     plt.show()

def saveProcessedJSON(processingOptions,dataSet):
    '''
    Saves files like "Fe_175GPa_2023-6-3_Inconel5_027_processed.json"
    '''
    data = {}
    data['fnameProcessed'] = dataSet.fileI.fnameProcessed
    data['pulse_duration'] = dataSet.metadata.pulse_duration
    data['pressure'] = dataSet.fileI.sample.pressure
    data['thermal_pressure_Tmelt'] = dataSet.fileI.sample.thermal_pressure_Tmelt
    if hasattr(dataSet.metadata,'Vbank_write'):
        data['pulse_frequency'] = dataSet.metadata.pulse_frequency
        data['nHeatingReps'] = dataSet.metadata.nHeatingReps
        data['Vbank_write'] = dataSet.metadata.Vbank_write
        if dataSet.metadata.lowV_measurement_Boolean:
            data['Vbank_low'] = dataSet.metadata.Vbank_lowV
    if hasattr(dataSet.metadata,'Vbank_read'):
        data['Vbank_read'] = dataSet.metadata.Vbank_read
    if processingOptions.processE_Boolean and hasattr(dataSet.metadata,'Rbuffer'):
        data['Rbuffer'] = dataSet.metadata.Rbuffer
        data['attenuation_Iprobe_dB'] = dataSet.metadata.attenuation_Iprobe_dB
    if processingOptions.processPMT_Boolean:
        data['Vbias_PMT_LeftRight'] = dataSet.metadata.Vbias_PMT_LeftRight
        data['aperture_diameter'] = dataSet.metadata.aperture_diameter
        data['focusing_lens_fLength'] = dataSet.metadata.focusing_lens_fLength


    if processingOptions.processE_Boolean:
        data['Electrical..t2smooth'] = dataSet.Electrical.t2smooth
        data['Electrical..n2smooth'] = dataSet.Electrical.n2smooth
        data['Electrical..Ch2use'] = np.ndarray.tolist(dataSet.Electrical.Ch2use)
        aa = dataSet.Electrical.tIndices4Vf
        if len(aa)>0:
            data['Electrical..index range to filter'] = [int(aa[0]),int(aa[-1])] 
        data['Electrical..Filter I and V Boolean'] = processingOptions.E.filter_I_and_V_Boolean
        data['Electrical..time'] = np.ndarray.tolist(dataSet.Electrical.time)
        aa = dataSet.Electrical.raw[3]*10
        if aa[0] != 0:
            data['Electrical..V++'] = np.ndarray.tolist(aa)
        data['Electrical..V+'] = np.ndarray.tolist(dataSet.Electrical.Vplus)
        data['Electrical..V-'] = np.ndarray.tolist(dataSet.Electrical.Vminus)
        data['Electrical..I'] = np.ndarray.tolist(dataSet.Electrical.II)
        data['Electrical..time, filtered'] = np.ndarray.tolist(dataSet.Electrical.ttf)
        data['Electrical..V+ - V-, filtered'] = np.ndarray.tolist(dataSet.Electrical.VVf)
        data['Electrical..I, filtered'] = np.ndarray.tolist(dataSet.Electrical.IIf)
        data['Electrical..R'] = np.ndarray.tolist(dataSet.Electrical.RRf)

    if processingOptions.process_photos_Boolean:
        if processingOptions.photo.fnameRaw4photo == dataSet.fileI.fnameRaw or processingOptions.photo.process_all_Boolean: # Plot photos from selected iExperiment
            attributes = ['LeftDirect','RightDirect','LeftPinhole','RightPinhole']

            # Serialization
            for attr in attributes:
                if hasattr(dataSet.photo,attr):
                    dd = getattr(dataSet.photo,attr)
                    data2add = dd.__dict__
                #  Add the parent class name
                    data2add= {'Photo..'+ attr+'..' +str(key): val for key, val in data2add.items()}
                    data = {**data,**data2add}


     #   del data['sample']
      #  del data['Vbank_list']

    if processingOptions.processPMT_Boolean:
        if 0:#'extra_focal_distance_microns' in data:
            data['extra_focal_distance_microns'] = dataSet.metadata.extra_focal_distance_microns
            data['sample_Z_CCW_microns'] = dataSet.metadata.sample_Z_CCW_microns

        for PMT, B1 in zip([dataSet.RightPMT, dataSet.LeftPMT],
                           [dataSet.RightPMTBoolean,dataSet.LeftPMTBoolean]):
            if B1:
                # I_total,time_plateau,
                attributes = [
                        'timeRange4Fit',
                        'T','sigma_T','e','sigma_e',
                        'fit_V',
                        'fit_Vdense',
                        'V_data',
                        ]
                for fit, name in zip([PMT.OneTimeWindow,PMT.PlanckFitMelt,PMT.PlanckFitFreeze],
                                                 # [PMT.Itotal_huh?, PMT.Itot_Tm,PMT.Itot_Tf],
                                                 # [PMT.time PMT.time_m,PMT.time_f],
                                                 ['OneTimeWindow','melt','freeze']):
                    # Serialization
                    for attr in attributes:
                        if hasattr(fit,attr):
                            aa = getattr(fit,attr)
                            # if isinstance(aa, (list, tuple, np.ndarray)):
                            if isinstance(aa, (np.ndarray)):
                                aa = np.ndarray.tolist(aa)
                            json_name = '%sPMT..%s..%s' % (PMT.side, name, attr)
                            data[json_name] = aa

                attributes_misstored_in_OneTimeWindow = [
                    'wavelengths_for_system_response',
                    'system_response_sum',
                    'V_Wlamp',
                    'T_Wlamp',
                    'e_Wlamp',
                    'wavelengths_for_Vdense',
                    'V_Wlamp_dense',
                    ]
                for attr in attributes_misstored_in_OneTimeWindow:
                    if hasattr(PMT.OneTimeWindow,attr):
                        aa = getattr(PMT.OneTimeWindow,attr)
                        if isinstance(aa, (np.ndarray)):
                            aa = np.ndarray.tolist(aa)
                        json_name = '%sPMT..%s' % (PMT.side, attr)
                        data[json_name] = aa

                    # if fit.T != []: 
                    #     data['%sPMT Planck Fit. %s. T, sigma T, e, sigma e' % (PMT.side, name)] = [fit.T,fit.sigma_T, fit.e, fit.sigma_e]
                    #     if fit.timeRange4Fit != []: 
                    #         data['%sPMT %s time range' % (PMT.side, name)] = fit.timeRange4Fit
                   #data['%sPMT Planck wavelength fit %s I (lambda)' % (PMT.side, name)] = [list(fit.wvDense),fit.fitDense]
                    # if I_total != []: data['%sPMT %s I total' % (PMT.side, name)] = I_total

                if not(not PMT.Pm): data['%sPMT..melt P' % (PMT.side)] = PMT.Pm
              #  data['%sPMT time for average emissions' % PMT.side] = PMT.t4avgEmissions
                # data['%sPMT time for filtering'] = PMT.timeRange2analyze
                data['%sPMT..t2smooth' % PMT.side] = PMT.t2smooth
                # print(PMT.n2smooth.dtype)
                # print(PMT.n2smooth)
                #quit()
                data['%sPMT..n2smooth' % PMT.side] = PMT.n2smooth
                data['%sPMT..Ch2use' % PMT.side] = np.ndarray.tolist(PMT.Ch2use)
                data['%sPMT..wavelengths2use' % PMT.side] = np.ndarray.tolist(PMT.wavelengths2use)
                data['%sPMT..wavelengths_for_system_response' % PMT.side] = np.ndarray.tolist(PMT.wavelengths2use)
                aa = np.ndarray.tolist(PMT.tIndices4Vf)
                if  processingOptions.PMT.fit_vs_time:
                    data['%sPMT..index range to filter' % PMT.side] = [aa[0],aa[-1]]
                    data['%sPMT..time filtered' % PMT.side] = np.ndarray.tolist(PMT.tt_f)
                    data['%sPMT..Vavg' % PMT.side] =np.ndarray.tolist( PMT.Vavg)
                    data['%sPMT..V14' % PMT.side] = np.ndarray.tolist(PMT.V14)
                    data['%sPMT..V14f' % PMT.side] = np.ndarray.tolist(PMT.V14f)
                    data['%sPMT..dV14fdt' % PMT.side] = np.ndarray.tolist(PMT.dV14fdt)
                    data['%sPMT..dV14fdtf' % PMT.side] = np.ndarray.tolist(PMT.dV14fdtf)
                  ## Calibration info
                # data['%sPMT standard lamp calibration T, e' % (PMT.side)] = [PMT.calibration_temperature, PMT.calibration_emissivity]
                # data['%sPMT standard lamp calibration voltages' % (PMT.side)] = PMT.LampCalibrationVoltages
                # fit = PMT.OneTimeWindow
                # data['%sPMT fit T, sigma T, e, sigma e' % PMT.side] = [fit.T,fit.sigma_T, fit.e, fit.sigma_e]
                # data['%sPMT time range for fit' % PMT.side] = fit.timeRange4Fit
                # data['%sPMT wavelengths' % PMT.side] = np.ndarray.tolist(fit.wavelengths2use)
                # if processingOptions.PMT.wideband_Planck_Boolean:
                #     data['%sPMT wavelengths for V_dense fit' % PMT.side] = np.ndarray.tolist(fit.wavelengths_for_Vdense)
                #     data['%sPMT V_dense fit' % PMT.side] = np.ndarray.tolist(fit.fit_Vdense)
                #     data['%sPMT V data' % PMT.side] = np.ndarray.tolist(fit.V_data)
                #     data['%sPMT fit V' % PMT.side ] = np.ndarray.tolist(fit.fit_V)
                    #data['%sPMT fit I' % PMT.side ] = np.ndarray.tolist(fit.fit_I)

                    if processingOptions.PMT.OneColorPyrometry:
                        data['%sPMT..Pyrometry temperature' % (PMT.side)] = np.ndarray.tolist(PMT.T1color)
                        data['%sPMT..Pyrometry temperature filtered' % (PMT.side)] = np.ndarray.tolist(PMT.T1color_f)
                        data['%sPMT..dTdt' % (PMT.side)] = np.ndarray.tolist(PMT.dTdt)
                        data['%sPMT..dTdt filtered' % (PMT.side)] = np.ndarray.tolist(PMT.dTdt_f)
    if hasattr(dataSet,'T_v_E'):
        heading = 'T-vs-E'
        for key, val in dataSet.T_v_E.items():
            data['%s..%s' % (heading, key)] = val

    f2save = dataSet.fileI.fnameProcessed + '.json'
    with open(dataSet.fileI.folder+f2save, 'w') as write_file:
        json.dump(data, write_file)
    print('Saved',f2save)
    copy_files_to_Zenodo_folders(dataSet.fileI.folder,f2save)
    return(f2save)
     
