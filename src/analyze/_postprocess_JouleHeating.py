"""
Created on Friday, Sep 2022

@author: Zack Geballe

Statistical analysis of identified plateaus

""" 

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon
import os
import json
import pdb

from ._process_Sequence import set_colors4plot
from ._process_functions_general import gsFig, color_melt_freeze
from ._postprocess_Fra import plot_Fra_1, plot_Fra_2

def postprocess_JouleHeating(datasets,processingOptions):
    fileI = datasets[0].fileI
    list_processed_filenames = convert_datasets_to_processed_list(datasets)
    processed_data = load_processed_list(fileI.folder,list_processed_filenames)
    if processingOptions.PMT.OneColorPyrometry:
        plot_plateau_temperature(fileI.folder, processed_data, T2mark = fileI.sample.T2mark) 
    if processingOptions.PMT.plot_temperature_trends:
        plot_temperature_trends(fileI,processed_data,processingOptions)
    if processingOptions.E.plot_narrow_electrical_and_Planck:
        plot_narrow_electrical_and_Planck(fileI,processed_data,processingOptions)
    if processingOptions.PMT.Fra_option1:
        plot_Fra_1(fileI,processed_data,processingOptions)
        plot_Fra_2(fileI,processed_data,processingOptions)
    return(processed_data)

def load_processed_list(folder,processedFileNames):
    '''
    Loads information from files like "2023-6-3_Inconel5_027_processed.json"
    '''
    print('processedFileNames:',processedFileNames) 
    processed_data = []
    for fname in processedFileNames:
        processed_data.append(processed_json_all(folder, fname))

    return(processed_data)

class processed_photo:
    def __init__(self,data,side,view):
        self.gaussian_fit = data['%s%s_gaussian_fit' % (side,view)]

# class processed_transition:
#     def __init__(self,data=[],side='Left',transition='melt'):
#         jName = '%sPMT Planck Fit %s T, sigma T, e, sigma e' % (side, transition)
#         try:
#             fit = data[jName]
#         except:
#             fit = [[],[],[],[]]                
#         self.T, self.sigma_T, self.e, self.sigma_e = fit 

class processed_Planck_fit:
    def __init__(self, data = [],side = 'Left',name = 'OneTimeWindow'):
#        aa = '%sPMT fit T, sigma T, e, sigma e' % side
        attributes = ['T','sigma_T','e','sigma_e',
                        'fit_V',#'wavelengths_for_Vdense',
                        'fit_Vdense','QE_sum','V_data',
                        'V_Wlamp',
                        'V_Wlamp_dense',
                        'wavelengths_for_QE',
                      #  'fit_I', 'wv',
                        'T_Wlamp',#'e_Wlamp'
                        'timeRange4Fit',
                      #  'wavelengths_4_Vdense',
                       # 'Vdense',
                       # 'wavelengths',
                        ]
        for attr in attributes:
            json_name = '%sPMT..%s..%s' % (side, name, attr) 
            # print(json_name)
            if json_name in data:
                bb = data[json_name]
                # print(bb)
                setattr(self,attr, bb)
        # pdb.set_trace()
        # if aa in data:
        #     self.T, self.sigma_T, self.e, self.sigma_e = data[aa]
        #     self.timeRange4Fit = data['%sPMT time range for fit' % side]
        #     self.wavelengths = data['%sPMT wavelengths' % side]
        #     bb = '%sPMT wavelengths for V_dense fit' % side
        #     if bb in data: 
        #         self.wavelengths_4_Vdense = data[bb]
        #         self.Vdense = data['%sPMT V_dense fit' % side]
        #         self.V_data = data['%sPMT V data' % side ]
        #         self.fit_V = data['%sPMT fit V' % side ] 
        #     cc = '%sPMT fit I' % side
        #     if cc in data:
        #         self.fit_I = data[cc]

class processed_json_PMT:
    def __init__(self, data, side):
        for json_name,attr_name in [
            ['%sPMT..time filtered' % side, 'time'],
            ['%sPMT..Vavg' % side, 'Vavg'],
            ['%sPMT..V14' % side, 'V14'],
            ['%sPMT..V14f' % side, 'V14f'],
            ['%sPMT..dV14fdt' % side, 'dV14fdt'],
            ['%sPMT..dV14fdtf' % side, 'dV14fdtf'],
            ['%sPMT..T_Wlamp' % (side), 'T_Wlamp'],
            ['%sPMT..V_Wlamp' % (side), 'V_Wlamp'],
            ['%sPMT..Pyrometry temperature' % (side), 'T1color'],
            ['%sPMT..Pyrometry temperature filtered' % (side), 'T1color_f'],
            ['%sPMT..dTdt' % (side), 'dTdt'],
            ['%sPMT..dTdt filtered' % (side), 'dTdt_f'],
            ['%sPMT..n2smooth' % side, 'n2smooth'],
            ['%sPMT..t2smooth' % side, 't2smooth'],
            ['%sPMT..wavelengths2use' % side, 'ww2use'],
            ['%sPMT..wavelengths_for_Vdense' % side, 'ww4Vdense'],
            ['%sPMT..wavelengths_for_system_response' % side, 'ww4QE'],
            ['%sPMT..system_response_sum' % side, 'QE_sum'],

            ]:       
            if json_name in data:
                setattr(self,attr_name,data[json_name])

        for name in ['OneTimeWindow','melt','freeze']:
            setattr(self,name,processed_Planck_fit(data,side,name=name))
        # Extract dT/dt_melt
        if hasattr(self.melt,'timeRange4Fit') and  hasattr(self.melt,'dTdt_f'):
            self.melt.t_index = np.argmin(np.abs(self.time-np.mean(self.melt.timeRange4Fit)))
            self.melt.dTdt_f = self.dTdt_f[self.melt.t_index]

        try:
            self.Direct = processed_photo(data,side,'Direct')
            self.Pinhole = processed_photo(data,side,'Pinhole')
        except:
            print('No postprocessing photos loaded in _process_PMT_functions')
        # else:
        #     print('No aa in data in _process_PMT_functions')
        #     self.T1color_f = []
        #     self.melt = processed_transition()
        #     self.freeze = processed_transition()
        

class processed_json_Electrical:
    def __init__(self, data):
        for json_name,attr_name in [
            ['Electrical..t2smooth','t2smooth'],
            ['Electrical..n2smooth','n2smooth'],
            ['Electrical..Ch2use', 'Ch2use'],
            ['Electrical..index range to filter','time_index_to_filter'],
            ['Electrical..time','time'],
            ['Electrical..V+','Vplus'],
            ['Electrical..V-','Vminus'],
            ['Electrical..I','II'],
            ['Electrical..time, filtered','ttf'],
            ['Electrical..V+ - V-, filtered','VVf'],
            ['Electrical..I, filtered','IIf'],
            ['Electrical..R','RRf'],
            ['Electrical..Filter I and V Boolean','filter_I_and_V_Boolean'],
            ]:
            if json_name in data:
                setattr(self,attr_name,data[json_name])
        if hasattr(self,'Vplus') and hasattr(self,'Vminus'):
            #Simplest processing
            self.VV = list(np.array(self.Vplus) - np.array(self.Vminus))
            # Plan to add ppf, eef, but only if calling same functions are in _process_E.py
# class processed_json_TvE:
#     def __init__(self, data):
#         base = 'T-vs-E..'
#         for json_name, attr_name in [
#             [base+]
#             ]

class processed_json_all:
    '''
    Load processed data. To add more attributes:
        - store an attribute in dataSet in _process_PMT.py, _process_E.py, etc.
        - save the attribute in the .json file using in _process_functions_general.py
        - load the PMT attribute here
        - plot the attribute in _plot_processed_data.py
    '''
    def __init__(self, folder, fname):
        with open(folder + fname) as f:
            data = json.load(f)
        # Option to look at data
        kk = data.keys()
        # for k in kk:
            # print(k)
        if 'fnameProcessed' in data.keys():           
            self.fnameProcessed = data['fnameProcessed']
            self.pressure = data['pressure']
            if "thermal_pressure_Tmelt" in data.keys():
                aa = data['thermal_pressure_Tmelt']
            else:
                aa = 0
            self.thermal_pressure_Tmelt = aa
        if 'aperture_diameter' in data.keys():
            self.aperture_diameter = data['aperture_diameter']
            self.Vbias_PMT_LeftRight = data['Vbias_PMT_LeftRight']
            # try: self.pulse_duration = data['pulse_duration']
            # except: self.pulse_duration = []
            self.pulse_duration = data['pulse_duration']
            try:
                dZ1 = data['extra_focal_distance_microns']
                dZ2 = data['sample_Z_CCW_microns']
            except:
                dZ1 = 0; dZ2 = 0
            self.extra_focal_distance_microns = dZ1
            self.sample_Z_CCW_microns = dZ2

        self.Left = processed_json_PMT(data,'Left')
        self.Right = processed_json_PMT(data,'Right')
        self.Electrical = processed_json_Electrical(data)
        if 'T-vs-E..t4T' in data:
            self.TvE = {}
            for key, val in data.items():
                if 'T-vs-E..' in key:
                    self.TvE[key.replace('T-vs-E..','')] = val

        ## Debugging ###
        if 0:
            print('Zack Debugging...')
            print('self.__dict__.keys()')
            print(self.__dict__.keys())
            print('self.Left.__dict__.keys()')
            print(self.Left.__dict__.keys())
            print('self.Left.OneTimeWindow.__dict__.keys()')
            print(self.Left.OneTimeWindow.__dict__.keys())
            print('self.Left.melt.__dict__.keys()')
            print(self.Left.melt.__dict__.keys())
            pdb.set_trace()
            quit()
    # VrepAvg = np.array(data['VrepAvg'])


def list_for_captions(datasets):
    for dd in datasets:
        # print(dd.__dict__)
        # pdb.set_trace()
        t2print = 'nHeatingReps = %.0f' % dd.metadata.nHeatingReps
        if dd.RightPMTBoolean:
            # pdb.set_trace()
            t2print += '; t2smooth R = %.1e' % dd.RightPMT.t2smooth
        if dd.LeftPMTBoolean:
            t2print += '; t2smooth L = %.1e' % dd.LeftPMT.t2smooth
        print(t2print)
    
    return()

def convert_datasets_to_processed_list(datasets):
    ll = []
    for dd in datasets:
        folder = dd.fileI.folder
        fname = dd.fileI.fnameProcessed + '.json'
        if os.path.exists(folder+fname):
            ll.append(fname)
        else:
            raise Warning('%s not found' % fname)
    return(ll)
#['Ir_0GPa_2022-10-3_stump6_048_processed.json', 'Ir_0GPa_2022-10-5_stump6_033_processed.json', 'Ir_0GPa_2022-10-5_stump6_034_processed.json']

def weighted_mean_std(x, dx_in = [0]):
    if dx_in[0] == 0:
        dx_in = np.ones(np.shape(x))
    ww =  dx_in.astype('float')**-2
    x_avg = np.average(x,weights=ww)
    # Formal uncertainty analysis from https://en.wikipedia.org/wiki/Weighted_arithmetic_mean#Dealing_with_variance
    sigma_xbar_squared = np.sum(ww)**-1 
    if len(x) > 1:
        reduced_chi_squared = np.sum(ww*(x-x_avg)**2)/(len(x)-1)
    else:
        reduced_chi_squared = 1
    # print('red_chi2 = ', reduced_chi_squared)
    dx = (sigma_xbar_squared*reduced_chi_squared)**0.5 #standard error of the weighted mean (variance weights, scale corrected)
    sigma_x_avg = np.sqrt(1 / np.sum(ww))
    # From ChatGPT on Apr 18
    # Residuals from weighted mean
    residuals = x - x_avg
    # Weighted sample variance (normalized by effective degrees of freedom)
    variance_numerator = np.sum(ww * residuals**2)
    variance_denominator = np.sum(ww) - (np.sum(ww**2) / np.sum(ww))  # "effective" degrees of freedom
    # Conservative uncertainty estimate
    sigma_x_avg_conservative = np.sqrt(variance_numerator / variance_denominator)
    return(x_avg,dx,sigma_x_avg,sigma_x_avg_conservative)


def plot_temperature_trends(fileI, processed_data, processingOptions):
    def plot_T_vs(x_vals_LeftRight,ii2plot,name2save = '',colors_Boolean = False,
        xlimits = [],xlabel='Misalignment ($\mu$m)',figN = 203):

        gs = gsFig(figN = figN, figsize = (7,7), nrows = 2, ncols = 2,wspace = 0.4, 
            hspace = 0.5,left = 0.15,label_subfigures_Boolean = False) 
        set_colors4plot(processed_data)
        for jj,side in zip([0,1],['Left','Right']):
            for iii in ii2plot:
                xx = x_vals_LeftRight[iii,jj]
                yy1 = trends.Tmelt[iii,jj]
                yy2 = trends.Tmax[iii,jj]
                if (xx or xx==0):
                    if yy1:
                        gs.axes[0+jj].plot(xx,yy1,'o')
                    if yy2:
                        gs.axes[2+jj].plot(xx,yy2,'o')
            gs.axes[0+jj].set_title('%s side \n' % side)
            gs.axes[0+jj].set_ylabel('Plateau temperature (K)')
            gs.axes[2+jj].set_ylabel('Peak temperature (K)')
            for kk in [0,2]:
                gs.axes[kk+jj].set_xlabel(xlabel)
                if xlimits != []:
                    gs.axes[kk+jj].set_xlim(np.array(xlimits))
                Tlim = Tlimits[kk+jj]
                if type(Tlim[0])==float and type(Tlim[0])==float:
                    gs.axes[kk+jj].set_ylim()

        #Save fig
        plt.savefig(fileI.folder+name2save, bbox_inches = "tight",transparent = False,dpi=250)
        print('Saved',name2save)
        return()

    class trends:
        def __init__(self,processed_data):
            lineout_xfit = []
            aperture_diameter = []
            Tmelt = []
            Tmax = []
            dZ1 = []
            dZ2 = []
            Vbias_PMT_LeftRight = []
            for dd in processed_data:
                aperture_diameter.append(dd.aperture_diameter)
                dZ1.append(dd.extra_focal_distance_microns)
                dZ2.append(dd.sample_Z_CCW_microns)
                Vbias_PMT_LeftRight.append(dd.Vbias_PMT_LeftRight)
                xx = []
                T1 = []
                T2 = []                
                for processed_side in [dd.Left,dd.Right]:
                    if hasattr(processed_side,'Direct'):
                        try:
                            gaussian_xx = processed_side.Direct.gaussian_fit[0]
                        except:
                            gaussian_xx = 0
                    else:
                        gaussian_xx = 0
                    if hasattr(processed_side.melt,'T'): T1.append([processed_side.melt.T])
                    else: T1.append(None)
                    aa = processed_side.T1color_f
                    if len(aa) > 0: T2.append(np.max(processed_side.T1color_f))
                    else: T2.append(None)
                    aa = gaussian_xx
                    if isinstance(xx,float): xx.append(gaussian_xx)
                    else: xx.append(None)
                    # for aa,bb in zip([processed_side.melt.T,
                    #     np.max(processed_side.T1color_f),
                    #     gaussian_xx],
                    #     [T1,T2,xx]):
                    #     if aa == []:
                    #         aa = None
                    #     bb.append(aa)
                Tmelt.append(T1)
                Tmax.append(T2)
                lineout_xfit.append(xx)
            self.lineout_xfit = lineout_xfit
            self.Tmelt = np.array(Tmelt)
            self.Tmax = np.array(Tmax)
            self.NA = np.array(aperture_diameter)/2/10 #10 mm EFL
            self.extra_focal_distance_microns = np.array(dZ1)
            self.sample_Z_CCW_microns = np.array(dZ2)
            self.Vbias_PMT_LeftRight = np.array(Vbias_PMT_LeftRight)

    trends = trends(processed_data)

    # pdb.set_trace()
    # if (trends.lineout_xfit[0] == []):
    if trends.lineout_xfit[0][0] == None:
        misalignment_Boolean = False
    else:
        misalignment_Boolean = True 
        trends.lineout_xfit = np.array(trends.lineout_xfit)*1e6

    ## Choose plot limits
    Tlimits = []
    for TT in [trends.Tmelt[:,0],trends.Tmelt[:,1],trends.Tmax[:,0],trends.Tmax[:,1]]:
        TTT = np.array(TT,dtype = float)
        T1 = np.nanmin(TTT); T2 = np.nanmax(TTT); dT = T2-T1
        Tlimits.append([T1-dT/10,T2+dT/10])
    NA_limits = [0,0.45]
    dZ_limits = [-5,35]
  #  print('NA',trends.NA)

    figN = 203
    if misalignment_Boolean:
        lll = np.array(trends.lineout_xfit,dtype=float)
        x1 = np.nanmin(lll); x2 = np.nanmax(trends.lineout_xfit); dx = x2-x1
        xfit_limits = [x1-dx/10,x2+dx/10]
        plot_T_vs(trends.lineout_xfit,ii2plot = np.r_[0:len(processed_data)],
            name2save = fileI.fnameSequence+'T-vs-Misalignment.jpg',xlimits = xfit_limits,figN=figN)
        figN += 1

    NA = np.c_[trends.NA,trends.NA]
    plot_T_vs(NA,ii2plot = np.r_[0:len(processed_data)],
        name2save = fileI.fnameSequence+'T-vs-aperture.jpg',xlimits = NA_limits,xlabel='NA',figN=figN)
    figN += 1

    V_PMT = trends.Vbias_PMT_LeftRight
    plot_T_vs(V_PMT,ii2plot = np.r_[0:len(processed_data)],
        name2save = fileI.fnameSequence+'T-vs-V_PMT.jpg',xlabel='- V$_{\mathrm{PMT}}$ (V)',figN=figN)
    figN += 1

    aa = np.c_[trends.extra_focal_distance_microns,trends.extra_focal_distance_microns]
    bb = np.c_[trends.sample_Z_CCW_microns,-trends.sample_Z_CCW_microns]
    dZ = aa+bb
   # print('dZ',dZ)
   # print(trends.Tmelt)
   # print(trends.Tmax)
    plot_T_vs(dZ,ii2plot = np.r_[0:len(processed_data)],
        name2save = fileI.fnameSequence+'T-vs-dZ.jpg',xlimits = dZ_limits,xlabel='delta Z ($\mu$m)',figN=figN)
    figN += 1

    if processingOptions.photo.sequenceOfPDFsBoolean:
        ii = 1
        for dd in processed_data:
            ffp = dd.fnameProcessed
            ff2save= '%s_sequence-up-to-%s_'% (ffp[:-19], ffp[-18:-15])
            if misalignment_Boolean:
                plot_T_vs(trends.lineout_xfit,ii2plot = np.r_[0:ii],
                    name2save = ff2save+'T-vs-Misalignment.jpg',xlimits=xfit_limits)
            plot_T_vs(NA, ii2plot = np.r_[0:ii],
                name2save = ff2save+'T-vs-aperture.jpg',xlimits = NA_limits,xlabel='NA')
            ii+= 1

    return()

def plot_plateau_temperature(folder, processed_data, new_fname2save='plateaus', T2mark = []):
        # processed_PMT_data_set
    # sample
    # base_name
    # plot_options
    fig_initialized = False

    TdT_melt = []
    e_de_melt = [[],[]]
    iFile = 0
    # color_melt,color_freeze = color_melt_freeze()
    lr_mf = [[False,False],[False,False]]
    for DD in processed_data:
        for iSide, side, symbol in zip([0,1],[DD.Left,DD.Right],['o','s']):
            for iDirection,transition,color in zip([0,1],
                                             [side.melt,side.freeze],
                                             color_melt_freeze()): 
            # for SS,colorMelt,colorFreeze in zip([DD.RightPMT,DD.LeftPMT],['b','k'],['c','g']):     
                if hasattr(transition,'T') and not( not transition.T):# != []:
                    if fig_initialized == False:
                        fig,axx = plt.subplots(3,1,figsize = (4,10),
                            gridspec_kw={'left':0.3,'top':0.95-0.1,'wspace':0.4,'hspace':0.4})
                        fig_initialized = True
                    # Label each symbol at most once
                    if not(lr_mf[iSide][iDirection]):
                        label = '%s %s' % (['Left','Right'][iSide],['Melt','Freeze'][iDirection])
                        lr_mf[iSide][iDirection] = True
                    else:
                        label = None
                    axx[0].errorbar(iFile+iSide*0.2+iDirection*0.1, transition.T, yerr = transition.sigma_T, fmt = symbol,color=color,label=label)     
                    axx[iSide+1].errorbar(iFile+iSide*0.2+iDirection*0.1, transition.e, yerr = transition.sigma_e, fmt = symbol,color=color)     
                    if iDirection == 0:        
                        TdT_melt.append([transition.T,transition.sigma_T])
                        e_de_melt[iSide].append([transition.e,transition.sigma_e])
        iFile +=1
        if fig_initialized:
            axx[0].set_ylabel('T melt/freeze (K)')
            axx[0].legend(loc='lower right', bbox_to_anchor=(1.0, 1.05))
            axx[1].set_ylabel('e melt/freeze,\nLeft PMT')
            axx[2].set_ylabel('e melt/freeze,\nRight PMT')
            for ii in [0,1,2]:
                axx[ii].set_xlabel('File number')
    if len(TdT_melt) == 0:
        print('No melting plateaus identified.')
        return()
    else:
        for i_ax, ydy_melt, s2print in zip([0,1,2],[TdT_melt,e_de_melt[0],e_de_melt[1]],['T melt','emissivity LeftPMT','emissivity RightPMT']):
            if ydy_melt != []:
                ydy_melt = np.asarray(ydy_melt)
                if len(np.shape(ydy_melt)) > 1:
                    yy, dyy = ydy_melt[:,0],ydy_melt[:,1]
                else:
                    yy, dyy = ydy_melt
                y0, dy0 = np.mean(yy),np.std(yy)
                print('mean +- std of %s: %.2f +- %.2f K (%.0f melt detections)' %(s2print,y0,dy0,len(yy)))
                print('  <d %s_i>_i: %.2f K' % (s2print,np.mean(dyy)))
                print('  min d %s_i: %.2f K' % (s2print,np.min(dyy)))
                print('dyy',dyy)
                polygon_info = zip([y0],[dy0],[color_melt_freeze()[0]])
                if 0: # Extra statistics
                    meanVar, d_meanVar, d_meanVar2, d_meanVar3 = weighted_mean_std(yy,dx_in = dyy)
                    print('Variance-weighted mean +- standard error of %s: %.2f +- %.2f' %(s2print,meanVar,d_meanVar))
                    print('   +- %.2f (ChatGPT standard error of weighted mean)' % d_meanVar2)
                    print('   +- %.2f (ChatGPT Conservative)' % d_meanVar3)
                    dTsqrt_n = d_meanVar*len(yy)**0.5
                    print('  dT * sqrt(n) = %.0f K' % dTsqrt_n)
                    polygon_info = zip([y0,meanVar],[dy0,d_meanVar],[color_melt_freeze()[0],'g'])
                '''Plot averages and literature'''
                xlimits = axx[i_ax].get_xlim()
                for y,dy,color in polygon_info:
                    axx[i_ax].plot(xlimits,[y,y],'-',color=color)
                    if 1: #Patch
                        a,b = xlimits
                        c = y-dy; d = y+dy
                        xPoly = [a,b,b,a,a]
                        yPoly = [c,c,d,d,c]
                        poly = Polygon(np.c_[xPoly,yPoly], facecolor=color, edgecolor='none',alpha = 0.3,zorder = -10)
                        axx[i_ax].add_patch(poly)
                # if T2mark != []:
                #     if i_ax == 0 :
                #         axx[i_ax].plot(xlimits,[T2mark,T2mark],'k--')
        
        #Save fig
        name2save =new_fname2save+'.pdf'
        plt.savefig(folder+name2save, bbox_inches = "tight",transparent = False)
        print('Saved',name2save)

        ## Option to print ranges of I14m_US, etc
        if 0:
            for II in [I14m_US, I14m_DS, I14f_US, I14f_DS]:
                if II !=[]:
                    range_I14 = (np.max(II)-np.min(II))/np.mean([np.max(II),np.min(II)])
                    print('range_I^1/4',range_I14)

    return()

def plot_narrow_electrical_and_Planck(fileI,processed_data,processingOptions):
    if processingOptions.processE_Boolean or processingOptions.processPMT_Boolean:
        aa = gsFig(figsize = (2.5,10),nrows=6, ncols = 1, axes2skip = [3],
               left = 0.35, right = 0.95, bottom = 0.05, top = 0.98,
               hspace = 0.18,
               label_subfigures_Boolean = False)
        # Alternative fig shape:
            # aa = gsFig(figsize = (3,10),nrows=5, ncols = 1,
    #        left = 0.35, right = 0.95, bottom = 0.05, top = 0.95,
    #        hspace = 0.3,
    #        label_subfigures_Boolean = False)
    for dd in processed_data:
        if processingOptions.processE_Boolean:
            # I(t), V(t), R(t)
            EE = dd.Electrical
            time = np.array(EE.time)*1e6
            ttf = np.array(EE.ttf)*1e6
            plt.axes(aa.axes[0])
            plt.plot(time,EE.II,'-',color = [0.7, 0.7, 0.7],zorder = -40)
            plt.plot(ttf,EE.IIf,'k-')
            tlim = np.array(processingOptions.timeLimits.t_limits4plot)
            for i,t in enumerate(tlim): 
                if t != None:
                    tlim[i] *= 1e6
            plt.xlim(tlim)
            # plt.xlabel('Time ($\mu$s)' )
            plt.ylabel('Current (A)')
            plt.axes(aa.axes[1])
            plt.plot(time,EE.VV,'-',color = [0.7, 0.7, 0.7],zorder = -40)
            plt.plot(ttf,EE.VVf,'k-')
            plt.plot(time,EE.Vplus,'r-')
            plt.plot(time,EE.Vminus,'b-')
            plt.xlim(tlim)
            # plt.xlabel('Time ($\mu$s)' )
            plt.ylabel('Voltage (V)')
            plt.axes(aa.axes[2])
            plt.plot(ttf,EE.RRf,'k-')
            plt.xlabel('Time ($\mu$s)' )
            plt.ylabel('Resistance ($\Omega$)') 
        if processingOptions.processPMT_Boolean:
            # V(lambda)
            for i,side in enumerate(['Left','Right']):
                PMT = getattr(dd,side) 
                fit = PMT.OneTimeWindow
                plt.axes(aa.axes[3+i])
                ww = np.array(PMT.ww2use)*1e9
                dww = ww[1]-ww[0]
                fit_V = np.array(fit.fit_V)*1e3
                meas_V = np.array(fit.V_data)*1e3
                wwDense = np.array(PMT.ww4Vdense)*1e9
                fit_Vdense = np.array(fit.fit_Vdense)*1e3
                for i2, V in  enumerate(meas_V):
                    xx = ww[i2]+[-dww/2,dww/2]
                    plt.plot(xx,[V,V],'k-')
                plt.plot(ww,meas_V,'ko')    
                plt.plot(wwDense,fit_Vdense,'b-')
                plt.plot(ww,fit_V,'c.')
                plt.ylim(None,0)
                plt.ylabel('%s MA-PMT \n Voltage (mV)' % side)
                # plt.ylabel('%s-side emissions (mV)' % side)
                # plt.ylabel('%s-side \n thermal emissions (mV)' % side)
                if i == 1:
                    plt.xlabel('Wavelength (nm)')          

    return()

if __name__ == "__main__":

    folder = '../outputs/AmbientP/'
    processedFileNames =  [
    # 'W_0GPa_2021-12-14_W_020_process_Ed.json',
      'W_0GPa_2021-12-14_W_021_process_Ed.json',
       'W_0GPa_2021-12-14_W_022_process_Ed.json',
       'W_0GPa_2021-12-14_W_023_process_Ed.json',
        'W_0GPa_2021-12-14_W_024_process_Ed.json',
         'W_0GPa_2021-12-14_W_025_process_Ed.json',
          'W_0GPa_2021-12-14_W_026_process_Ed.json']
    folder = '../outputs/Fe/Fe_#2_Apr2022/'
    processedFileNames = [
            'Fe_77GPa_2022-5-6_#2_038_process_Ed.json',
            'Fe_77GPa_2022-5-6_#2_030_process_Ed.json',
            'Fe_77GPa_2022-5-6_#2_040_process_Ed.json',
            'Fe_77GPa_2022-5-6_#2_041_process_Ed.json',
            'Fe_77GPa_2022-5-6_#2_042_process_Ed.json',
            ]
    folder = '../outputs/Fe/Fe_Inconel2_Apr2022/'
    processedFileNames = [
        'Fe_74GPa_2022-5-11_Inconel2_039_process_Ed.json', 
        'Fe_74GPa_2022-5-11_Inconel2_038_process_Ed.json', 
        'Fe_74GPa_2022-5-11_Inconel2_037_process_Ed.json',
        'Fe_74GPa_2022-5-11_Inconel2_036_process_Ed.json']

    plot_plateau_temperature(folder, processedFileNames)