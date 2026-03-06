"""
Created on Mon Nov  1 16:36:51 2021

@author: Zack Geballe

This file contains key functions and classes for analyzing PMT data.
"""
import pdb # For debugging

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

from ._process_functions_general import rainbow4plotting, date_summation, gsFig, auto_mark_T_and_R, filter_timeseries
from ._process_Picoscope_functions import loadPicoScopeDataJSON

class PMT_options:
    def __init__(self, raw = 0,
            fit_vs_time = 1,
            TwoParamPlanckBoolean = False, 
            OneParamPlanckBoolean = False, 
            n2increase_resolution4_Planck_fits_vs_time = 4,
            Vt_Boolean = True,
            OneColorPyrometry=True,
            two_color_T = 0,
            show_legend = False,
            emissivityByHand_Boolean = False, 
            emissivityByHand_Value_LeftRight = [1,1],
            plot_errors = 0, 
            enable_identifys = 1,
            PlanckFitWhenNoPlateau_Boolean = False, 
            identify_delta_T = 200,\
            plotAllOneParamFits = False, 
            dJdt_Tm = [], 
            dJdt_Tf = [],
            PMTemp_gsFigs=[],
            sequenceOfPDFsBoolean = False,
            Tlimits = [None,None],
            dTdt_limits = [None,None],
            em_limits = [0,None],
            Tlimits4sequence = [1500,6000],
            timeLimits4sequence = [],
            gridlines_Boolean = False,
            plot_unfiltered_Boolean = True,
            plot_temperature_trends =  False,
            wideband_Planck_Boolean = True,
            label_subfigures_Boolean = True,
            plot_QE_Boolean = False,
            label_curves_Boolean = False,
            Fra_option1 = False,
            Fra_option2 = False,
            plot_filename_text_Boolean = False,
            freeze_Planck_Boolean = False,
            reference_Vbias_PMT_LeftRight = [None,None],
            seagul_options = {"Boolean":False},
            ):
       # self.folder2save = folder2save
        for aa in [Tlimits,Tlimits4sequence,timeLimits4sequence]:
            if len(aa) == 0:
                aa = [None,None]
        self.raw = raw
        self.fit_vs_time = fit_vs_time
        self.TwoParamPlanckBoolean = TwoParamPlanckBoolean
        self.OneParamPlanckBoolean = OneParamPlanckBoolean
        self.n2increase_resolution4_Planck_fits_vs_time = n2increase_resolution4_Planck_fits_vs_time
        self.Vt_Boolean = Vt_Boolean
        self.OneColorPyrometry = OneColorPyrometry
        self.two_color_T = two_color_T
        self.show_legend = show_legend
        self.emissivityByHand_Boolean = emissivityByHand_Boolean
        self.emissivityByHand_Value_LeftRight = emissivityByHand_Value_LeftRight
        self.plot_errors = plot_errors
        self.enable_identifys = enable_identifys
        self.PlanckFitWhenNoPlateau_Boolean = PlanckFitWhenNoPlateau_Boolean
        self.identify_delta_T = identify_delta_T
        self.plotAllOneParamFits= plotAllOneParamFits 
        self.dJdt_Tm = dJdt_Tm
        self.dJdt_Tf = dJdt_Tf
        self.PMTemp_gsFigs = PMTemp_gsFigs
        self.sequenceOfPDFsBoolean = sequenceOfPDFsBoolean
        if sequenceOfPDFsBoolean and label_subfigures_Boolean:
            raise Exception('Not allowed to use sequenceOfPDFsBoolean and label_subfigures_Boolean')
        self.Tlimits = Tlimits
        self.dTdt_limits = dTdt_limits
        self.em_limits = em_limits
        self.Tlimits4sequence = Tlimits4sequence
        self.timeLimits4sequence = timeLimits4sequence
        self.gridlines_Boolean  = gridlines_Boolean 
        self.plot_unfiltered_Boolean = plot_unfiltered_Boolean
        self.plot_temperature_trends  = plot_temperature_trends 
        self.wideband_Planck_Boolean = wideband_Planck_Boolean 
        self.label_subfigures_Boolean = label_subfigures_Boolean
        self.plot_QE_Boolean = plot_QE_Boolean
        self.label_curves_Boolean = label_curves_Boolean
        self.Fra_option1 = Fra_option1
        self.Fra_option2 = Fra_option2
        self.plot_filename_text_Boolean = plot_filename_text_Boolean
        self.freeze_Planck_Boolean = freeze_Planck_Boolean
        self.reference_Vbias_PMT_LeftRight = reference_Vbias_PMT_LeftRight
        self.seagul_options = seagul_options

class PMTempFile:
    def __init__(self,folder='',fname='',side='', label='',
            #t4avgEmissions  = [1e-6,4.5e-6],
            timeRange2analyze = [1e-6,4.5e-6],
            tIndices4Vf = [],
            t2smooth = 0.5e-6, n2smooth = [], Ch2use = np.r_[1:6],
            wavelengths2use = [],
            calibration_temperature = [],calibration_emissivity = 1,
            identify_Tm = 0,identify_Tf = 0,identify_delta_T = 0,
            emissivity_m = [],Tm = [],Pm = [],Tf = [], 
            Itot_Tm = [], Itot_Tf = [],
            I14m = 0, I14f = 0,time_m = [], time_f = [],
            PlanckFitMelt = [], PlanckFitFreeze = [],
            tt_f = [], Vavg = [], V14 = [], V14f = [],
            dV14fdt = [], dV14fdtf = [],
            LampCalibrationVoltages=[],
            PlanckFitWhenNoPlateau_trange = [],
            edgeCh_shows_ground_loop_Boolean = False,
            saveOneFitAsMeltPlateau = False,
            # To be deprecated
            Ch0_shows_ground_loop_Boolean = [],
            ): 
        if Ch0_shows_ground_loop_Boolean  != []:
            raise Exception('Error message from Zack: \'Ch0_shows_ground_loop_Boolean\' has been renamed \'edgeCh_shows_ground_loop_Boolean\'')
        self.folder = folder
        self.fname = fname
        self.side = side
        self.label = label
       # self.t4avgEmissions = t4avgEmissions 
        self.timeRange2analyze = timeRange2analyze
        self.tIndices4Vf = tIndices4Vf
        self.t2smooth = t2smooth
        self.n2smooth = n2smooth
        self.Ch2use = Ch2use
        self.wavelengths2use = wavelengths2use
        self.calibration_temperature = calibration_temperature
        self.calibration_emissivity = calibration_emissivity
        self.identify_Tm = identify_Tm
        self.identify_Tf = identify_Tf
        self.identify_delta_T = identify_delta_T
        self.emissivity_m = emissivity_m
        self.Tm = Tm
        self.Pm = Pm
        self.Tf = Tf
        self.Itot_Tm = Itot_Tm
        self.Itot_Tf = Itot_Tf
        self.I14m = I14m
        self.I14f = I14f
        self.time_m = time_m
        self.time_f = time_f
        self.PlanckFitMelt = PlanckFitMelt
        self.PlanckFitFreeze = PlanckFitFreeze
        self.tt_f = tt_f
        self.Vavg = Vavg
        self.V14 = V14
        self.V14f = V14f
        self.dV14fdt = dV14fdt
        self.dV14fdtf = dV14fdtf
        self.LampCalibrationVoltages = LampCalibrationVoltages
        self.PlanckFitWhenNoPlateau_trange = PlanckFitWhenNoPlateau_trange 
        self.edgeCh_shows_ground_loop_Boolean = edgeCh_shows_ground_loop_Boolean 
        self.saveOneFitAsMeltPlateau = saveOneFitAsMeltPlateau
        
class PMTempCalibrations():
    def __init__(self, WlampFileOptions,   wvCal2interp, AllChans = np.r_[0:7], WlampTime2use = [], groundLoopFileOpts = []):
        self.WlampFileOpts = WlampFileOptions
        self.AllChans = AllChans
        ### Wavelength calibration
        f1 = interpolate.interp1d(wvCal2interp[0], wvCal2interp[1], fill_value='extrapolate')
        self.wavelengths = f1(AllChans)
        self.WlampTime2use = WlampTime2use
        self.groundLoopFileOpts = groundLoopFileOpts

def Planck(wl,T):
    h = 6.626e-34; kB = 1.38e-23; c = 3.0e8 #SI units
    I = 2*h*c**2*wl**-5/(np.exp(h*c/(kB*wl*T))-1) #Units: W/sr/m^3
    return(I) 

def integratedPlanck(diameter_spot=10e-6,
    NA_objective=0.26, #0.40 for 20x, 0.26 for 10x
    wl_range=[400e-9,850e-9],
    T=2000,
    print_details_Boolean = False):
    hh = 6.62e-34 #kg m^2/s
    cc = 2.99e8 #m/s
    theta = np.arcsin(NA_objective) #radians
    Omega = 4*np.pi*np.sin(theta/2)**2 #sr
    ww = np.linspace(wl_range[0],wl_range[1],100)
    dw = ww[1]-ww[0]
    II_W = 0
    II_ph = 0
    for i in np.r_[0:len(ww)]:
        II = Planck(ww[i],T)*dw #W/sr/m^2
        II *= np.pi*(diameter_spot/2)**2 #W/sr
        II *= Omega #W
        II_W += II
        freq = cc/ww[i]
        II_ph += II/(hh*freq) #photons
    if print_details_Boolean:
        print('NA = %.2f, so theta = %.2f radians' %(NA_objective, theta))
        print('%i to %i nm' %(wl_range[0]*1e9, wl_range[1]*1e9))
        print('%.1f micron diameter spot' %(diameter_spot*1e6))
        print('I total: %.1e W' %(II))
    return(II_W,II_ph)

def PlanckNphotons(wl,T):
    h = 6.626e-34; c= 3.0e8
    n = []
    for ww in wl:
        I = blackbody(ww,T) #W/sr/m^3
        f = c/ww
        E = h*f #J/photon
        n.append(I/E) #photon/s/sr/m^3
    return(np.array(n))

def TwoParamPlanckFunction(wl, e, T):
    # if e > 1: ### Option to force emissivity <= 1 ####
    #     e = 2-e
    I =  e*Planck(wl,T)
    return(I)

def OneParamPlanckFunction(e_wl, T):
    e, wl = e_wl[0],e_wl[1:]
    I =  e*Planck(wl,T)
    return(I)

def unpack_ww_QE(ww_QE):
    ww_dense, QE_each_Ch = ww_QE[0],ww_QE[1:]
    dww_dense = ww_dense[1]-ww_dense[0]
    nCh2use = np.shape(QE_each_Ch)[0]
    return(ww_dense,QE_each_Ch,dww_dense,nCh2use)

def integrand4wideband(ww,QE_each_Ch,iCh,e,T):
    return(e*Planck(ww,T)*QE_each_Ch[iCh])

def TwoParamPlanck_wideband(ww_QE, e, T):
    # if e > 1: ### Option to force emissivity <= 1 ####
    #     e = 2-e
    ww_dense,QE_each_Ch,dww_dense,nCh2use = unpack_ww_QE(ww_QE)
    V = []
    for iCh in np.r_[0:nCh2use]:
       #V.append(np.mean(e*Planck(ww_dense,T)*QE_each_Ch[iCh]*7))
       V.append(7*np.mean(integrand4wideband(ww_dense,QE_each_Ch,iCh,e,T)))
    V = np.asarray(V)
    return(V)

def OneParamPlanck_wideband(e_ww_QE, T):
    e = e_ww_QE[0,0]
    ww_QE = e_ww_QE[1:]
    ww_dense,QE_each_Ch,dww_dense,nCh2use = unpack_ww_QE(ww_QE)
    V = []
    for iCh in np.r_[0:nCh2use]:
       #V.append(np.mean(e*Planck(ww_dense,T)*QE_each_Ch[iCh]*7))
       V.append(7*np.mean(integrand4wideband(ww_dense,QE_each_Ch,iCh,e,T)))
    V = np.asarray(V)
    return(V)

def ww_centroid(ww_QE,fit):
    ww_dense,QE_each_Ch,dww_dense,nCh2use = unpack_ww_QE(ww_QE)
    centroid = []
    for ii in np.r_[0:nCh2use]:
        VV = fit.e*dww_dense*Planck(ww_dense,fit.T)*QE_each_Ch[ii]
      #Simpler version for debugging:  VV = Planck(ww_dense,fit.T)*QE_each_Ch[ii]
        centroid.append(np.sum(VV*ww_dense)/np.sum(VV)) #7 for seven channels
    return(np.asarray(centroid))

class PlanckFit:
    def __init__(self, 
        I=[], 
        wv=[], 
        nParams=2, 
        eGuessOrFix = 0.5,
        Tguess = 3000, 
        weights=[]):
        debug_mode = False
        if len(I) == 0: #initialize
            self.e = []; self.sigma_e = [] 
            self.T = []; self.sigma_T = []
            # self.fitDense = []; self.wvDense = [] 
            # self.wv = []; self.fit = []
            # self.wavelengths_for_Vdense = []; self.fit_Vdense = []; self.fit_V = []
        else:
            if len(weights) == 0 :
                sigma = None
            else:
                sigma = 1/np.sqrt(weights)
            if nParams == 2:
                if len(wv) < 2:
                    raise Exception('Need at least two channels for a two parameter fit. Please change Ch2use.')
                if debug_mode:
                    popt, pcov = curve_fit(TwoParamPlanckFunction, wv, I, p0=[eGuessOrFix,Tguess], maxfev=5000)
                else:
                    eGuessOrFix*=3
                    Tguess = 4000
                    if 0: # Debug
                        plt.figure()
                        plt.plot(wv,I,'ko-')
                        plt.plot(wv,TwoParamPlanckFunction(wv,eGuessOrFix,Tguess),'r-')
                        plt.show()
                        pdb.set_trace()
                    popt, pcov = curve_fit(TwoParamPlanckFunction, wv, I, p0=[eGuessOrFix,Tguess],  maxfev=5000,
                                       sigma = sigma)
                self.e = popt[0]
                self.T = int(popt[1])
                #Errors & residuals
                self.sigma_e, b = np.sqrt(np.diag(pcov))
                if np.isinf(b): 
                    self.sigma_T = 1e9
                else:
                    self.sigma_T = int(b)
                self.wvDense = np.linspace(wv[0],wv[-1],100)
                self.fitDense = TwoParamPlanckFunction(self.wvDense, self.e, self.T)
                fit = TwoParamPlanckFunction(wv, self.e,self.T)
                avg_residual = np.sqrt(np.mean((fit-I)**2))
                avg_residual_percent = avg_residual/np.mean(I)*100
                if 1:
                    y_meas = I 
                    y_calc = TwoParamPlanckFunction(wv,*popt)
                    print('rms norm x 1e3 %.2f' % (rms_weighted_norm(y_calc,y_meas,weights)*1e3))
                if debug_mode:
                    y_calc = TwoParamPlanckFunction(wv,1,2255)
                    print('rms norm 2255 K x 1e3',rms_weighted_norm(y_calc,y_meas,weights)*1e3)
                    print('Zack is debugging. Sorry Fra!')
                    quit()                 
            elif nParams == 1:
                e = eGuessOrFix
                self.e = e
                self.sigma_e = 0
                fixedParams = np.r_[e,wv]
                popt, pcov = curve_fit(OneParamPlanckFunction, fixedParams, I, p0=[Tguess], sigma = sigma, maxfev=5000)
                #Errors & residuals
                self.T = int(popt[0])
                self.sigma_T = int(np.sqrt(np.diag(pcov))[0])
                self.wvDense = np.linspace(wv[0], wv[-1], 100)
                fixedParamsDense = np.r_[e,self.wvDense]
                self.fitDense = OneParamPlanckFunction(fixedParamsDense, popt)
                fit = OneParamPlanckFunction(fixedParams, popt)
                avg_residual = np.sqrt(np.mean((fit-I)**2))
                avg_residual_percent = avg_residual/np.mean(I)*100
            else:
                Exception('nParams must be 1 or 2')
            self.wv = wv
            self.fit = TwoParamPlanckFunction(self.wv, self.e, self.T)
           # print('Average residual = %i' % avg_residual_percent, '%')

class greybody_inputs:
    def __init__(self,dataset,calibrations,t_pixel_range,jData,
        processed_Wlamp,metadata,nParams,eGuessOrFix, pOpts, Tguess = 3000):
        self.dataset = dataset
        self.calibrations = calibrations
        self.t_pixel_range = t_pixel_range
        self.jData = jData
        self.processed_Wlamp = processed_Wlamp
        self.metadata = metadata
        self.nParams = nParams
        self.eGuessOrFix = eGuessOrFix
        self.pOpts = pOpts
        self.Tguess = Tguess

class greybody_outputs:
    def __init__(self,fit,V_data,I_corr,dI_corr):
        self.fit = fit 
        self.V_data = V_data
        self.I_corr = I_corr
        self.dI_corr = dI_corr

def greybody_fit_and_intensity_narrowband(gg_in):
    V_data,I_corr,dI_corr = intensity4planck(
        gg_in.dataset,
        gg_in.calibrations,
        gg_in.t_pixel_range,
        gg_in.jData,
        gg_in.processed_Wlamp,
        metadata=gg_in.metadata)#,calibrations)
    fit = PlanckFit(
        I=I_corr,
        wv=gg_in.dataset.wavelengths2use,
        nParams=gg_in.nParams,
        eGuessOrFix = gg_in.eGuessOrFix,
        Tguess = gg_in.Tguess,
        weights = dI_corr**-2 )#V_data)
    fit.fit_V = fit.fit*V_data/I_corr
    fit.T_Wlamp = gg_in.processed_Wlamp.temperature
    return(greybody_outputs(fit, V_data,I_corr,dI_corr))

def rms_weighted_norm(y_calc,y_meas,weights=[]):
    if len(weights) == 0:
        weights = np.ones(np.shape(y_calc))
    dy = y_calc-y_meas
    if np.min(weights)<0:
        raise Exception('weights must be non-negative')
    weights = weights/np.sum(weights)
    rms = np.sum(weights*(dy/y_meas)**2)**0.5 / len(y_meas)
    return(rms)



def greybody_fit_and_intensity_wideband(gg_in):
    def construct_QE_each_Ch():
        ''' 
        Use the idea from https://stats.stackexchange.com/questions/209360/interpolating-binned-data-such-that-bin-average-is-preserved
        Summary:
        - (A) integrate V_Wlamp dlambda, (B) interpolate with a cubic spline, (C) differentiate to recover a dense version of V_Wlamp
        - use the result to calculate QE_each_Ch, a matrix that encodes QE vs. lambda for each channel
        - use QE_each_Ch to fit data
        '''
        # (A) Integrate V_Wlamp along wavelength
        ww_all_plus1 = np.r_[ww_all[0]-dww/2,ww_all+dww/2] 
        int_V_Wlamp = [0]
        for VV in V_Wlamp:
            int_V_Wlamp.append(int_V_Wlamp[-1]+VV*dww)

        #(B) Interpolate the integral
        nat_cub_spline = interpolate.CubicSpline(np.flipud(ww_all_plus1),np.flipud(int_V_Wlamp),bc_type='natural')
        nDenser = 100
        dw_dense = dww/nDenser
        ww_dense_plus1 = np.linspace(ww_all_plus1[0],ww_all_plus1[-1],7*nDenser+1)
        ww_dense = ww_dense_plus1[:-1]+dw_dense/2 
        ww2plot = np.linspace(ww_all_plus1[Ch2use[0]],ww_all_plus1[Ch2use[-1]+1],len(Ch2use)*nDenser+1)

        int_V_Wlamp_dense = nat_cub_spline(ww_dense_plus1)

        # (C) Differentiate w/r/t wavelength to recover an interpolated version of V_Wlamp
        V_Wlamp_dense = (int_V_Wlamp_dense[1:]-int_V_Wlamp_dense[:-1])/dw_dense

        # Calculate QE 
        I_Wlamp_ww_dense = e_Wlamp*Planck(ww_dense,T_Wlamp)
        QE_dense_smooth = V_Wlamp_dense/I_Wlamp_ww_dense
        QE_each_Ch = np.zeros((7,len(QE_dense_smooth)))
        for iCh in np.r_[0:7]:
            QE_new = np.r_[[0.]*len(QE_dense_smooth)]
            i1 = int((iCh)*nDenser)
            i2 = int((iCh+1)*nDenser)
            QE_new[i1:i2] = QE_dense_smooth[i1:i2]

            ## Check if any used Channel has any negative values of interpolated voltage
            if any(QE_new > 0):
                if iCh in Ch2use:
                    raise Exception('Interpolated value of QE is negative in Ch %i, a channel that is being used! Quitting...' % iCh)
                ## Force integral of QE new to equal Wlamp
                QE_new = np.array([np.min((a,0)) for a in QE_new])
                new_norm_factor = np.sum(QE_new*I_Wlamp_ww_dense)*dw_dense/V_Wlamp[iCh]
                # print('new_norm_factor',new_norm_factor) 
                QE_new /= new_norm_factor

            QE_each_Ch[iCh,:] = QE_new

        if 0: # For debugging, visualize integral, spline, derivative
            rainbow4plotting()
            plt.figure()
            file2save = '/Users/zgeballe/Desktop/integrated_QE_%s.pdf' %gg_in.dataset.side
            plt.plot(ww_all_plus1,int_V_Wlamp,'ko-')
            plt.plot(ww_dense_plus1,int_V_Wlamp_dense,'r-')
            plt.xlabel('Wavelength (m)')
            plt.ylabel('Int (f2interp)')
            plt.savefig(file2save)
            print('Saved',file2save)
            plt.close()

        if gg_in.pOpts.PMT.plot_QE_Boolean:
            if gg_in.dataset.side == 'Left': iSide = 0
            else: iSide = 1
            PMT_fill_factor = 1
            data4json = {}
            ff = plt.figure(313)
            plt.gcf().sca(ff.axes[iSide])
            cc_rainbow = rainbow4plotting(7)
            plt.bar(ww_all*1e9, V_Wlamp*1e3, width = -dww*1e9*PMT_fill_factor, color='None', 
                edgecolor='k', facecolor='None', bottom=None, align='center', data=None)
            plt.plot(ww_dense*1e9,V_Wlamp_dense*1e3,'k--')
            plt.ylabel('$V_\mathrm{W}$ (mV)')
            data4json['V_W'] = list(V_Wlamp)
            data4json['wavelength for V_W'] = list(ww_all)
            data4json['V_W dense'] = list(V_Wlamp_dense)
            data4json['wavelength for V_W dense'] = list(ww_dense) 

            yy = plt.gca().get_ylim()
            ax_twin = plt.gcf().sca(ff.axes[iSide]).twinx()
            c4twin = 'r'            
            ax_twin.yaxis.label.set_color(c4twin)
            ax_twin.spines["right"].set_edgecolor(c4twin)
            ax_twin.tick_params(axis='y', colors=c4twin)
            ymax = 200
            plt.ylim(ymax,ymax*yy[1]/yy[0])
            ax_twin.set_xticklabels([])
            plt.plot(ww_dense*1e9,I_Wlamp_ww_dense*1e-9,c4twin)
            plt.ylabel('$B$(2255 K) (W sr$^{-1}$ m$^{-2}$ nm$^{-1}$)',
                rotation = -90,verticalalignment='bottom')
            plt.title(['(a)\n','(b)\n'][iSide])

            data4json['W lamp blackbody'] = list(I_Wlamp_ww_dense)

            plt.gcf().sca(ff.axes[iSide+2])
            QE_naive = V_Wlamp/I_theory
            plt.bar(ww_all*1e9, QE_naive*1e12, width = -dww*1e9*PMT_fill_factor, color='None', 
                edgecolor='k', facecolor='None', bottom=None, align='center', data=None)
           # plt.plot(ww_dense*1e9,QE_dense_smooth*1e6,'k-')
            for iCh in np.r_[0:7]:
                if iCh in Ch2use:
                    plt.plot(ww_dense*1e9,QE_each_Ch[iCh]*1e12,'o-',color = cc_rainbow[iCh]) 
                    data4json['System response channel %i' % iCh] = list(QE_each_Ch[iCh])
            data4json['Naive system response'] = list(QE_naive)

            plt.ylabel('$M$ (mV W$^{-1}$ sr m$^2$ nm)')#,fontsize=11)
            plt.xlabel('Wavelength (nm)')

            # file2save = '/Users/zgeballe/Desktop/QE_%s.pdf' %gg_in.dataset.side
            file1 = '/Users/zgeballe/Desktop/System_response.pdf'
            file2 = '/Users/zgeballe/Desktop/System_response_%s.json' % gg_in.dataset.side
            plt.savefig(file1)
            print('Saved',file1)
            with open(file2,'w') as fo:
                json.dump(data4json,fo)
            print('Saved', file2)
            if gg_in.dataset.side == 'Right': 
                plt.close()
                print('Quitting...')
                quit()

        return(QE_each_Ch,ww_dense,ww2plot, V_Wlamp_dense)


    ######## Unpack calibration stuff ##########
    Ch2use = gg_in.dataset.Ch2use
    V_Wlamp = np.array(gg_in.processed_Wlamp.V_average)[:-1] 
    ww_all = getattr(gg_in.calibrations.wavelength,gg_in.dataset.side).wavelengths
    dww = ww_all[1]-ww_all[0]
    print('dww =', int(dww*1e9), ' nm')
    e_Wlamp = gg_in.processed_Wlamp.emissivity
    T_Wlamp = gg_in.processed_Wlamp.temperature
    ##########################

    if 0: #Debugging option: set bluest channel to zero
        print('WARNING: Setting bluest channel to zero')
        V_Wlamp[-1] = 0

    I_theory = e_Wlamp*Planck(ww_all,T_Wlamp)

    QE_each_Ch,ww_dense,ww2plot, V_Wlamp_dense = construct_QE_each_Ch()

    V_data = np.mean(gg_in.jData.VrepAvg[Ch2use][:,gg_in.t_pixel_range],axis =1) 

    #Correct for V_PMT bias
    V_Wlamp *= gg_in.dataset.emissivity_correction_Vdata_by_Vlamp 
    QE_each_Ch *= gg_in.dataset.emissivity_correction_Vdata_by_Vlamp 

    QE_avg2use = V_Wlamp[Ch2use]/I_theory[Ch2use]
    I_corr = V_data/QE_avg2use
    I_corr = np.nan_to_num(I_corr)
    dV_data = error_estimate_average_voltage(gg_in.jData,gg_in.t_pixel_range)[Ch2use]

    ### FIT #######
    if gg_in.nParams == 2:
        fixedParams = np.r_['0,2', ww_dense, QE_each_Ch[Ch2use]] #first row is ww_dense, other rows are QE_each_Ch[Ch2use]
    #  guess_old = TwoParamPlanckFunction(gg_in.dataset.wavelengths2use,1,2255)
        popt, pcov = curve_fit(TwoParamPlanck_wideband, fixedParams, V_data, p0=[gg_in.eGuessOrFix,gg_in.Tguess], 
       #  sigma = dV_data, maxfev=5000)
        sigma = None, maxfev=5000)
    else:
        fixedParams = np.r_['0,2', 
                    gg_in.eGuessOrFix*np.ones(np.shape(ww_dense)), 
                    ww_dense, 
                    QE_each_Ch[Ch2use]] #first row is all epsilons, next row is ww_dense, other rows are QE_each_Ch[Ch2use]
        popt, pcov = curve_fit(OneParamPlanck_wideband, fixedParams, V_data, p0=gg_in.Tguess, sigma = None, maxfev=5000)
        popt = [gg_in.eGuessOrFix,popt[0]]
        pcov = [[0,0],[0,pcov[0][0]]]

    print('popt',popt)
    print(pcov)
    if 0: #Debugging option
        weights = dV_data**-2
        y_meas = V_data
        y_calc = TwoParamPlanck_wideband(fixedParams,*popt)
        print('rms norm x 1e3 = %.1f' % (rms_weighted_norm(y_calc,y_meas,weights)*1e3))

    fit = PlanckFit() # initialize
    fit.e = popt[0]
    fit.T = int(popt[1])
    #Errors & residuals
    fit.sigma_e, b = np.sqrt(np.diag(pcov))
    if np.isinf(b): 
        fit.sigma_T = 1e9
    else:
        fit.sigma_T = int(b)
    fit.wvDense = ww2plot
    fit.fitDense = TwoParamPlanckFunction(fit.wvDense, fit.e, fit.T)
    # fit.ww_data_centroid = ww_centroid(fixedParams,fit)
    if gg_in.nParams == 2:
        fit.fit_V = TwoParamPlanck_wideband(fixedParams, fit.e, fit.T)
    else:
        fit.fit_V = OneParamPlanck_wideband(fixedParams,fit.T)
    # Find nonzero QE values
    ww_QE_nonZero = []
    for jj in np.r_[0:len(ww_dense)]:
        aa = np.min(QE_each_Ch[Ch2use,jj])
        if aa < 0:
            ww_QE_nonZero.append([ww_dense[jj], aa])
    ww_QE_nonZero = np.array(ww_QE_nonZero)
    fit.wavelengths_for_Vdense = ww_QE_nonZero[:,0]
    fit.fit_Vdense = ww_QE_nonZero[:,1]*TwoParamPlanckFunction(fit.wavelengths_for_Vdense,fit.e,fit.T)
    fit.fit_I = fit.fit_V/QE_avg2use

    fit.QE_sum = np.sum(QE_each_Ch[Ch2use,:],axis =0) 
    fit.wavelengths_for_QE = ww_dense

    # mvl = []
    # mv = []
    # jj = 0
    # for V in fit.fit:
        # if 
    #     # I = V/QE_avg2use[jj]
    #     V_for_MeanValue = integrand4wideband(ww_dense,QE_each_Ch,Ch2use[jj],fit.e,fit.T)
    #     i_mv = np.argmin(np.abs(V_for_MeanValue-V))
    #     ww = ww_dense[i_mv]
    #     mvl.append(ww)
    #     mv.append(fit.fitDense[np.argmin(np.abs(ww-fit.wvDense))])
    #     jj +=1
    # fit.ww_MeanValueLocation = np.array(mvl)
    # fit.MeanValue = np.array(mv)
    dI_corr = dV_data/V_data * I_corr

    if 1: # For debugging
        print('Calculating narrowband for comparison...')
        fit_old = PlanckFit(
                I=I_corr,
                wv=gg_in.dataset.wavelengths2use,
                nParams=gg_in.nParams,
                eGuessOrFix = gg_in.eGuessOrFix,
                Tguess = gg_in.Tguess,
                # weights = dV_data**-2 )
                weights = dI_corr**-2 )
      #  weights = [])
       # print('Rel dI_corr**-2',dI_corr**-2/np.mean(dI_corr**-2))

        print('T wideband = %i K'% fit.T)
      #  print('T narrowband 1 = %i K'% gg_in.Tguess)
        print('T narrowband 2 =  %i K'% fit_old.T)
        print('delta T (wide - narrow) = %i K' % (fit.T-fit_old.T))

    if 0:
        #Misfit debugging:
        m1 = (fit.fit_V-V_data)/V_data
        print('wideband misfit V, normalized:', m1)
        fit2 = []
        jj = 0
        m2 = (fit.fit_I-I_corr)/I_corr
        print('wideband misfit I_corr, normalized:', m2)
        if 0: # To plot  not-dense-fit
            fit.wvDense = np.array(fit.ww_data_centroid)
            fit.fitDense = np.array(fit2)
        fit3 = []
        jj = 0
        for ww in fit_old.wv:
            ii = np.argmin(np.abs(ww-fit_old.wvDense))
            fit3.append(fit_old.fitDense[ii])
            jj += 1
        m3 = (fit3 - I_corr)/I_corr
        print('narrowbar misfit I_corr, normalized:', m3)

    # Add info
    fit.V_data = V_data
    fit.V_Wlamp = V_Wlamp
    fit.T_Wlamp = T_Wlamp
    fit.e_Wlamp = e_Wlamp
    fit.V_Wlamp_dense = V_Wlamp_dense
    fit.QE_description = '%s wavelengths per channel, %s channels' % (int(len(V_Wlamp_dense)/7),7)
    
    # Clear "fit" so that processed.json doesn't have extraneous information
    for ss in ['fit_I','fitDense','wvDense']:
        delattr(fit,ss)
    return(greybody_outputs(fit, V_data, I_corr, dI_corr))

def smoothing_time(dataSet,total_time_for_fit):

    PMT_rise_time = 100e-9 # s
    tt_smooth = [PMT_rise_time,
                 dataSet.t2smooth,
                 total_time_for_fit
                 ]
    smoothing_time = np.sqrt(np.sum(np.array(tt_smooth)**2))
    return(smoothing_time)

def shot_noise(V_data,dataSet,total_time_for_fit, metadata):
    pulse_bandwith_product = 2*np.pi #Zack's bad guess
    pulse_bandwith_product = 0.44 # minimum for a Gaussian pulse
    bandwidth = pulse_bandwith_product/smoothing_time(dataSet,total_time_for_fit)/metadata.nHeatingReps
  #  print('bandwidth:',bandwidth)
    # Calculate theoretical uncertainty
    pp=np.polyfit(np.log([550,700]), np.log([1e5,3e6]),1)
    if dataSet.side == 'Left':
        iSide = 0
    else:
        iSide = 1
    log_gain=np.polyval(pp,np.log(metadata.Vbias_PMT_LeftRight[iSide]))
    gain = np.exp(log_gain)
    I_k = (V_data*10)/(2.5e3*gain) #Amps
    e_charge=1.602176634e-19 # C/electron
    dV = (2*e_charge*bandwidth*1.2*abs(I_k))**0.5 * 2.5e3*0.1*gain

    return(dV)

def n_independent_voltages(jData,t_pixel_range):
    PMT_rise_time = 100e-9 #s
    nPts = t_pixel_range[-1]-t_pixel_range[0]
    dt = jData.time[1]-jData.time[0]
    nn = np.max((1,nPts*dt/PMT_rise_time))
    return(nn)

def error_estimate_average_voltage(jData,t_pixel_range):
    dV = np.std(jData.VrepAvg[:][:,t_pixel_range], axis = 1)/n_independent_voltages(jData,t_pixel_range)**0.5
    # dV = np.sqrt(np.abs(np.mean(jData.VrepAvg[:][:,t_pixel_range], axis = 1)))
   # print('dV',dV)
    return(dV)

def intensity4planck(dataSet,calibrations,t_pixel_range,jData,processed_Wlamp,metadata):
    V_data = np.mean(jData.VrepAvg[dataSet.Ch2use][:,t_pixel_range],axis =1) 
    V_Wlamp = np.array(processed_Wlamp.V_average)[dataSet.Ch2use] * dataSet.emissivity_correction_Vdata_by_Vlamp
    dV_Wlamp = np.array(processed_Wlamp.dV_average)[dataSet.Ch2use] * dataSet.emissivity_correction_Vdata_by_Vlamp
    e = processed_Wlamp.emissivity
    T = processed_Wlamp.temperature
    dww = np.mean(np.abs(dataSet.wavelengths2use[1:]-dataSet.wavelengths2use[0:-1])/2)
    I_theory = e*Planck(dataSet.wavelengths2use,T)#dww)
    I_corr = V_data/V_Wlamp*I_theory
    I_corr = np.nan_to_num(I_corr)
    total_time_for_fit = metadata.nHeatingReps*(jData.time[t_pixel_range[-1]]-jData.time[t_pixel_range[0]])
    dV_data = error_estimate_average_voltage(jData,t_pixel_range)[dataSet.Ch2use]
    ## Option to use shot noise estimate instead
    if 0:
        dV_shot = shot_noise(V_data,dataSet,total_time_for_fit,metadata)
        dV_data = dV_shot
    if 1: 
        dI_corr = dV_data/V_data * I_corr
    else:
        dI_corr = np.sqrt((dV_data/V_Wlamp)**2 + (dV_Wlamp*V_data/V_Wlamp)**2)*I_theory
        print('Ch', dataSet.Ch2use)
        print('dV/V (%)         ', [float('%.2f' % ii) for ii in dV_data/V_data*100])
        print('dI_corr/I_corr (%)', [float('%.2f' % ii) for ii in dI_corr/I_corr*100])
    return(V_data,I_corr,dI_corr)

def T_OneColor(OneTimeWindow, dataSet, processed_Wlamp, jData, calibrations,processingOptions):
    ee = OneTimeWindow.e
    if processingOptions.PMT.wideband_Planck_Boolean:
        ww4sum = OneTimeWindow.wavelengths_for_QE
        lambda_response = OneTimeWindow.QE_sum
    else:
        ww4sum = dataSet.wavelengths2use
        bb = TwoParamPlanckFunction(dataSet.wavelengths2use,processed_Wlamp.emissivity,processed_Wlamp.temperature)
        lambda_response = np.array(processed_Wlamp.V_average)[dataSet.Ch2use]/bb * dataSet.emissivity_correction_Vdata_by_Vlamp #V/ (W/sr/m^2/nm), averaged over time interval
    dww = ww4sum[1]-ww4sum[0]
    T4interp = np.r_[1000:7000:20] #K
    V4interp = []
    for T in T4interp:
        I_greybody = TwoParamPlanckFunction(ww4sum, ee, T) #W/sr/m^2/nm
        V4interp.append(np.sum(I_greybody*lambda_response)*dww) #V

    f_I2T = interpolate.interp1d(V4interp, T4interp, fill_value='extrapolate')

    # Options to extract details for discussion of RSI paper
    if 0:
        f_T2I = interpolate.interp1d( T4interp,V4interp, fill_value='extrapolate')
        TtoList = [1900,2100,2600,3000]
        VtoList = np.array(f_T2I(TtoList))*1e9
        print('T',TtoList)
        print('V*1e9',VtoList)
        quit()
    if 0:
        plt.figure()
        plt.loglog(T4interp,np.array(V4interp)*1e9,'b')
        #plt.plot(T4interp, V4interp[20]*(T4interp/T4interp[20])**4 * 1e9,'r')
        plt.xlabel('Temperature (K)')
        plt.ylabel('int(V dlambda) (V nm)')
        plt.legend(('Our system, our wavelength band','T^4 scaling'))
        plt.xlim(1900,2600)
        plt.show()
        quit()

    T1color = []
    VV = jData.VrepAvg
    if 0: # Option to test whether filtering before interpolating matters
        for jj in dataSet.Ch2use: 
           VV[jj] = filter_timeseries(jData.VrepAvg[jj],dataSet.n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
    for i in dataSet.tIndices4Vf:
        dww = dataSet.wavelengths2use[1]-dataSet.wavelengths2use[0]
        Vmeas = np.sum(VV[dataSet.Ch2use,i]*dww)#/time_response[i-dataSet.tIndices4Vf[0]] 
        T1color.append(f_I2T(Vmeas))
    return(np.array(T1color))
    
def Wien(lmd,ydatum):
    h = 6.62e-34; kB = 1.38e-23; c = 3.0e8
    d = 2*np.pi*h*c**2/ydatum/lmd**5
    if d<=0:
        print('Warning for two color fit: negative intensity increased to 1e-10')
        d = 1e-10
    return(kB/h/c*np.log(d))

def two_color_temperature(ll,yy):
    a = (1/ll[0] - 1/(ll[1]))
    b =  (Wien(ll[0],yy[0])-Wien(ll[1],yy[1]))
    return(a/b)

def avg_two_color_temperature(wavelength_info,ydata,plot_options,ax2use,delta_i_min=300,delta_i2use = 500):
    wl_cal,wl3,wl4 = wavelength_info
    wl_ydata = wl_cal[wl3:wl4]
    tcT_stats = []
    ii = np.r_[delta_i_min:int(len(wl_ydata)*0.9)]
    for dww in ii:
        two_color_T = []
        ii2 = np.r_[0:len(wl_ydata)-dww]
        for i0 in ii2:
            ww = [i0,i0+dww]
            ll = np.array(wl_ydata)[ww]*1e-9
            yy = np.array(ydata)[ww]
            a = two_color_temperature(ll,yy)
            two_color_T.append(a)
        tcT_stats.append([np.mean(two_color_T),np.std(two_color_T)])
        if dww == delta_i2use:
            two_color_T_i2use = two_color_T
            wf_used = np.array(wl_ydata)[ii2]
    tcT_stats = np.array(tcT_stats)
    T2color,dT2color = tcT_stats[delta_i2use-delta_i_min,:]

    if 1:
        plt.figure(2)
        plt.axes(ax2use[0])
        curve = plt.plot(ii,tcT_stats[:,0],'-')
        c4text = curve[0].get_color()
        T_hi = tcT_stats[:,0]+tcT_stats[:,1]
        T_lo = tcT_stats[:,0]-tcT_stats[:,1]
        verts = np.c_[np.r_[ii,np.flipud(ii)],np.r_[T_hi,np.flipud(T_lo)]]
        poly = Polygon(verts,facecolor=c4text, edgecolor='none',alpha = 0.5)
        plt.gca().add_patch(poly)
        plt.ylim(np.min(T_lo),np.max(T_hi))
        plt.ylabel('Two color temperature (K)')
        plt.xlabel('Delta (pixel)')
        name2save = 'Two-color_temperature.pdf'
        plt.savefig(plot_options.folder2save+name2save, bbox_inches = "tight",transparent = False)
        print('Saved',name2save)  

        plt.axes(ax2use[1])
        curve = plt.plot(wf_used,two_color_T_i2use,'-')
        plt.xlabel('$\lambda_f$ (nm)')
        plt.ylabel('Two color temperature (K)')
        plt.title('Delta = '+str(delta_i2use)+' pixels')
        x4text = wl_ydata[0] + 20
        y4text = two_color_T_i2use[0]
        t4text = 'T ='+str(int(T2color))+'('+str(int(dT2color))+')'
        plt.text(x4text,y4text*0.9,t4text,color=c4text)

    return(T2color,dT2color)
        
def initialize_PMTemp_gsFigs(PMTempPlotOptions):
    d = {}
    plt.rcParams.update({'font.size': 14})
    if PMTempPlotOptions.raw:
        d["PMT_raw"] = gsFig(figN = 0,figsize = (8,8),nrows = 2,
                                    ncols = 2,wspace=0.5,hspace = 0.5, left=0.2,
                                    bottom = 0.15,top = 0.85, right = 0.9,
                                    iSide_matrix = [[0,1],
                                                    [0,1]],
                                    label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                    )
        
        
    if PMTempPlotOptions.freeze_Planck_Boolean:
        figsize=(7, 16); nrows=5; ncols=2;
    else:
         figsize=(7, 12); nrows=4; ncols=2;
    if PMTempPlotOptions.Vt_Boolean:
        d["PMT_Vt"] = gsFig(figN = 1, figsize=figsize,nrows=nrows,ncols=ncols, 
            # axes2skip=[5,11],
            wspace=0.7,hspace = 0.4,\
                left=0.2,bottom = 0.1,top = 0.9, right = 0.95,
                                         iSide_matrix = [[0,1]]*nrows,
                                         label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                        ) 
        
    if PMTempPlotOptions.two_color_T:
            d["TwoColorT"] = gsFig(figN = 2,figsize = (12,4),nrows = 1,
                                    ncols = 2,wspace=0.5,left=0.1,
                                    bottom = 0.15,top = 0.75, right = 0.70,
                                    iSide_matrix = [[0,1]],
                                    label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                    )   
            
    if PMTempPlotOptions.fit_vs_time:
        if PMTempPlotOptions.TwoParamPlanckBoolean:
            d["TwoParamPlanck"]=gsFig(figN=3,figsize=(6.5,12),nrows=4,
                                      ncols=2,wspace=0.5,hspace=0.3,left=0.15,
                                      bottom = 0.15,top = 0.9, right = 0.9,
                                      iSide_matrix = [[0,1],[0,1],[0,1],[0,1]],
                                      label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                      ) 
            
    if PMTempPlotOptions.OneParamPlanckBoolean:
        d["OneParamPlanck"]= gsFig(figN=5,figsize=(8,12),nrows=4,
                                      ncols=2,wspace=0.5,hspace=0.3,left=0.15,
                                      bottom = 0.15,top = 0.9, right = 0.9,
                                      iSide_matrix = [[0,1],[0,1],[0,1]],
                                      label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                      ) 
        
    if PMTempPlotOptions.OneColorPyrometry:
        d["OneColorPyrometry"]= gsFig(figN = 6,figsize=(8,7),nrows=2,
                                      ncols=2,wspace=0.5,hspace = 0.3,
                                      left=0.15,bottom = 0.15,top = 0.9, 
                                      right = 0.9,
                                      gridlines_Boolean = PMTempPlotOptions.gridlines_Boolean,
                                      iSide_matrix = [[0,1],[0,1]],
                                    label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                      ) 

        d["P-T_path"] = gsFig(figN = 7,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8,
        # d["P-T_path"]= gsFig(figN = 7,figsize=(4,3),nrows=1,
        #                               ncols=1,wspace=0.5,hspace = 0.3,
        #                               left=0.2,bottom = 0.2,top = 0.9, 
        #                               right = 0.9,
                                      gridlines_Boolean = PMTempPlotOptions.gridlines_Boolean,
                                      iSide_matrix = [[0,1],[0,1]],
                                    label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
                                      ) 

    #Initialize a figure for optional system response plot
    if PMTempPlotOptions.plot_QE_Boolean:
        # d["QE"] = gsFig(figN = 313,figsize = (7,10),nrows = 3,
        #                             ncols = 2,wspace=0.5,hspace = 0.3, left=0.15,
        #                             bottom = 0.08,top = 0.95, right = 0.95,
        #                             iSide_matrix = [[0,1],[0,1],[0,1]],
        #                             label_subfigures_Boolean = PMTempPlotOptions.label_subfigures_Boolean
        #                                )
        d["QE"] = gsFig(figN = 313,figsize = (10,5.5),nrows = 2,
                                ncols = 2,wspace=0.7,
                            #hspace = 0.5,
                            hspace = 0,
                                 left=0.15,
                                bottom = 0.1,top = 0.9, right = 0.85,
                                iSide_matrix = [[0,1],[0,1],[0,1]],
                               label_subfigures_Boolean = False,#PMTempPlotOptions.label_subfigures_Boolean
                                   )

    if PMTempPlotOptions.seagul_options["Boolean"]:
        d["seagul"] = gsFig(figN = 314,**PMTempPlotOptions.seagul_options["kwargs_PT_summary_plot"])
        #     axes = plt.subplots(1,1,figsize=(6,3),gridspec_kw={'left':0.2,
        # 'right':0.6,'bottom':0.2})
    if PMTempPlotOptions.plot_filename_text_Boolean:
        d["filenames"] = gsFig(figN = 315,figsize = (10,5),nrows = 1,
                                ncols = 1,wspace=0.7)
    return(d)

def savePMTfigs(processingOptions,folder,PMTempAxes,fileI,sequenceBoolean=False):
    aa = PMTempAxes
    for name in aa:
        if sequenceBoolean:#processingOptions.PMT.sequenceOfPDFsBoolean:
            fEndings = ['.jpg']
            base_name = fileI.fname_up_to
#            base_name = '%s-up-to-%3f' % (base_name, fileI.)
        else:
            fEndings = ['.pdf']
            base_name = fileI.fnameSequence
        for fEnding in fEndings:
            name2save =  base_name+name+fEnding
            plt.figure(aa[name].figN)
            auto_mark_T_and_R(aa[name],fileI)
            plt.savefig(folder+name2save, dpi = 200, bbox_inches = "tight",transparent = False)
            print('Saved',name2save)
    return

def pinhole_to_camera_Terr(Ncounts,ncols, T):
    # dT = T * 0.05 * np.sqrt(250/Ncounts)*(1+3.5e-3*(T-2685)) # 16 Mar 2020 with Ncounts total
    dT = T * 0.05 * np.sqrt(2.5/(Ncounts/ncols))*(1+3.5e-3*(T-2685)) # 16 Mar 2020 with Ncounts per column
    dT /= 1.5 # 24 Mar 2020 - fix with 250 to 1000 lambda-pixels
    dT = T * 0.01 * np.sqrt(2.5/(Ncounts/ncols))*(1+3.5e-3*(T-2685))  # 0.008 to 0.011 ad hoc 25 Mar 2020
    return(dT)

def two_color_temperature_error(T = 2000, ww = [600e-9, 800e-9], dI_by_I = [0.05, 0.05]):
    h = 6.626e-34
    c = 2.99e8
    kB = 1.38e-23
    dT = T**2 * kB/(h * c) * (1/ww[0]-1/ww[1])**-1 * (dI_by_I[0]**2 + dI_by_I[1]**2)**0.5
    return(dT/T, dT)

if __name__ == "__main__":
    if 0:
        dT_by_T,dT = two_color_temperature_error()
        print('dT = %.2f K' % dT)
        print('dT/T = %.4f' % dT_by_T)
    else:
        NA = 0.15
        wl_range =  [500e-9, 650e-9]
        I_W, I_ph = integratedPlanck(diameter_spot = 4e-6, wl_range = wl_range, NA_objective = NA, print_details_Boolean=True)
        print('%.2e photons per second' % I_ph)
        dd = np.linspace(2e-6,20e-6,20)
        TT = np.linspace(1500,4000,11)
        II = []
        for T in TT:
            I2 = []
            for d in dd:
                I_W, I_ph = integratedPlanck(diameter_spot=d,T=T, wl_range = wl_range, NA_objective = NA)
                I2.append(I_ph)
            II.append(I2)

        II = np.array(II)
        #print(II)
        ll = np.r_[-10,-9,np.log10(9e-9),-8,-7,-6]
        ll = np.r_[-9:-4] # Watts
        ll = np.r_[11:17]
        # ll = np.log(np.r_[0.1e-9,9e-9,240e-9])
        plt.figure()
        plt.contour(dd*1e6,TT,np.log10(II),levels = ll)
        plt.xlabel('Hotspot diameter ($\mu$m)')
        plt.ylabel('Temperature (K)')
        cbar = plt.colorbar()
        cbar.set_label('log$_{10}$(Intensity) (ph/sec)', rotation=270)
        plt.show()



