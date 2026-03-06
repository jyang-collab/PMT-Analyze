"""
Created on Mon Nov  1 16:39:51 2021

@author: Zack Geballe

This file analyzes temperature-vs-time using PMT data
Called by: _process_Sequence_preJune2022.py
Calls: many functions in _process_PMT_functions.py
"""

import pdb # For debugging

import numpy as np
import copy
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Polygon
from matplotlib.patches import Ellipse
from matplotlib import patches
from scipy import interpolate, signal
from scipy.optimize import curve_fit

from ._process_functions_general import filter_timeseries, rainbow4plotting,\
color_melt_freeze, color_Planck_reg_smooth
from ._process_PMT_functions import *
from ._process_E_functions import *
from ._process_PMTvsE_functions import *

# def gaussian(xx,y0,A,x0,sigma_x ):
#     yy = y0+A*np.exp(-0.5*((xx-x0)/sigma_x)**2)
#     return(yy)    

# def plot_PMT_Pressure(fileI,dataSet,calibrationsBothSides,pOpts):
#     gaussianGuess = [-2e-4,4e-4,705e-9,5e-9]
#     dataSet.folder = fileI.folder
#     dataSet.fname = '%s_%sPMT.json'%(fileI.fnameRaw, dataSet.side)
#     jData = loadPicoScopeDataJSON(dataSet.folder,dataSet.fname)
#     dataSet.wavelengths2use = calibrationsBothSides.R.wavelengths[dataSet.Ch2use]
#     VrepAvg = jData.VrepAvg
#     if 1:
#         w0 = dataSet.wavelengths2use[0]
#         dw = dataSet.wavelengths2use[1]-w0
#         fname2 = '%s_%sPMT.json'%(fileI.fnameRaw, 'Left')
#         jData2 = loadPicoScopeDataJSON(dataSet.folder,fname2)
#         dataSet.wavelengths2use = w0 + np.r_[0:len(dataSet.wavelengths2use)*2]*dw
#         dataSet.Ch2use = np.r_[dataSet.Ch2use,dataSet.Ch2use+8]
#         print('WARNING: assuming 2nd half of spectrum saved as LeftPMT')
#         if 1:
#             print('WARNING: setting E2 = D2')
#             jData.VrepAvg[4] = jData.VrepAvg[3]
#         VrepAvg = np.r_[jData.VrepAvg,jData2.VrepAvg]
#         dVrep = np.r_[jData.dVrep,jData2.dVrep]
#     dt = jData.timeIntervalns*1e-9
#     total_t = (jData.n_at+jData.n_bt)*dt
#     if pOpts.autoAnalysisBoolean:
#         nT = pOpts.timeLimits.nTimeSegmentsForSmoothing
#         dataSet.t2smooth = total_t/nT
#     dataSet.n2smooth = int(np.max((int((dataSet.t2smooth/dt/2))*2+1, 3)))
#     nIntervals = int(np.floor((jData.n_at+jData.n_bt)/dataSet.n2smooth))
    
#     #Spectra
#     plt.figure()
#     ww = dataSet.wavelengths2use
#     wwDense = np.linspace(ww[0],ww[-1],100)
#     t2fit = []
#     wwFit = []
#     for i in np.r_[0:nIntervals]:
#         t2fit.append(i/nIntervals*total_t-jData.n_bt*dt)
#         ii = np.argmin(np.abs((jData.time-t2fit[-1])/dt))
#         yy = -VrepAvg[dataSet.Ch2use,ii]
#         dy = dVrep[dataSet.Ch2use,ii]
#         plt.errorbar(ww*1e9,yy*1e3,yerr=dy*1e3,fmt='-o')
#         if 1:
#             #Gaussian
#             guess = gaussian(ww,*gaussianGuess)
#             best_vals,covar = curve_fit(gaussian,ww,yy,p0=gaussianGuess)
#             fitDense = gaussian(wwDense,*best_vals)
#             wwFit.append(best_vals[2])
#             plt.plot(wwDense*1e9, fitDense*1e3,'r--')
#         else:
#             # Centroid fit
#             a = np.sum((ww*yy))/np.sum(yy)
#             plt.plot(np.array([a,a])*1e9,[0,np.max(yy*1e3)],'r--')
#             wwFit.append(a)
#     plt.xlabel('Wavelength (nm)')
#     plt.ylabel('-Voltage (mV)')
#     fname = '%s_Right_Spectrum.jpg' % (fileI.fnameRaw)
#     plt.savefig(fileI.folder+fname)
#     print('Saved',fname)
#     wwFit = np.array(wwFit)
#     t2fit = np.array(t2fit)
    
#     # Wavelength vs. time 
#     fig, ax1 = plt.subplots()
#     ax1 = plt.axes()
#     ax1.plot(t2fit*1e6,wwFit*1e9,'-o')
#     wLims = np.array(ax1.get_ylim())
#     plt.xlabel('Time (%s)' % tUnits1)
#     plt.ylabel('Central wavelength (nm)')    
#     ax2 = ax1.twinx()
#     ax2.set_ylabel('Pressure (GPa)')
#     pLims = (wLims - 694.24)/0.365 #GPa
#     ax2.set_ylim(pLims)
#     return()

def edit_PMT_plots(allFigs,processingOptions):
    def useAxes(gsFig2use):
        plt.figure(gsFig2use.figN)
        return(gsFig2use,int(iSide*gsFig2use.nAxes/2))

    if "PMT" in allFigs:
        if "PMT_Vt" in allFigs["PMT"]:
            for iSide in [0,1]:
                #Set ylim to (0,)
                gsFig2use, iAx0 = useAxes(allFigs["PMT"]["PMT_Vt"])
                for iPlot in [6]:
                    plt.gcf().sca(gsFig2use.axes[iPlot+iSide])
                    if processingOptions.PMT.wideband_Planck_Boolean:
                        plt.ylim([None,0])
                    else:
                        plt.ylim([0,None])   
    return()

def plot_PMT_Temperature(dataset_all, pOpts, PMTemp_gsFigs, attr2use ='RightPMT',n_datasets = -1):
    tScale = pOpts.timeLimits.timescale4plot
    tUnits1 = pOpts.timeLimits.timeUnits
    tUnits2 = pOpts.timeLimits.timeUnits4printing 
    color_melt, color_freeze = color_melt_freeze()
    color_Planck,color_Planck_smooth = color_Planck_reg_smooth(n_datasets)
    # if n_datasets:
    #     fit_color = 'm'
    # else:
    #     fit_color = color_Planck
    show_V_data_Boolean = False #Option to look at data, uncorrected

    def useAxes(gsFig2use):
        plt.figure(gsFig2use.figN)
        return(gsFig2use,int(iSide*gsFig2use.nAxes/2))
    
    def plot_Planck_fits_vs_time(gsFig2use,nParams,eGuessOrFix = 0.5):
        gsFig2use, iAx0 = useAxes(gsFig2use)
        
        a,b =  dataSet.timeRange2analyze
        c = dataSet.t2smooth
        print('Fit %.1f - %.1f us in %.1f %s intervals' %(a/tScale, b/tScale, c/tScale, tUnits2))
        di = int(np.ceil(dataSet.n2smooth/pOpts.PMT.n2increase_resolution4_Planck_fits_vs_time))
        i = dataSet.tIndices4Vf[0]

        t_pixel_range = np.r_[i:i+di]
        gg_in = greybody_inputs(dataSet,calibrations,t_pixel_range,jData,processed_Wlamp,metadata,nParams,eGuessOrFix,pOpts)
        dt_i = jData.time[di] - jData.time[0]
        tt = np.array([np.mean(jData.time[i:i+di]) for i in dataSet.tIndices4Vf])
        #Plot fit example at t = midpoint
        i2plot = np.argmin(np.abs(np.mean(dataSet.timeRange2analyze)-tt))

        TT = []
        dT = []
        ee = []
        de = []
        tt = []
        I_corr_list = []
        # while i+di <= dataSet.tIndices4Vf[-1]:
        for ii in  dataSet.tIndices4Vf[::di]:
            t_pixel_range = np.r_[ii:ii+di]
            gg_in = greybody_inputs(dataSet,calibrations,t_pixel_range,jData,processed_Wlamp,metadata,nParams,eGuessOrFix,pOpts)
            # V_data,I_corrNew,dI_corrNew = intensity4planck(dataSet,calibrations,t_pixel_range,
            #                                      jData,
            #                                      processed_Wlamp,
            #                                      metadata=metadata)#,calibrations)
            # ff = PlanckFit(I=I_corrNew,wv=dataSet.wavelengths2use,
            #                nParams = nParams,eGuessOrFix=eGuessOrFix,weights = dI_corrNew**-2)
            
            gg_out = greybody_fit_and_intensity_narrowband(gg_in)
            if pOpts.PMT.wideband_Planck_Boolean:
                gg_out_old = gg_out
                gg_out = greybody_fit_and_intensity_wideband(gg_in)

            I_corr_list.append(gg_out.I_corr)
            TT.append(gg_out.fit.T)
            dT.append(gg_out.fit.sigma_T)
            tt.append(np.mean(jData.time[gg_in.t_pixel_range]))
            if nParams == 2:
                ee.append(gg_out.fit.e)
                de.append(gg_out.fit.sigma_e)
            else:
                ee.append(gg_in.eGuessOrFix)
                de.append(0)

            # Find time of interest
            i2_target = i2plot+dataSet.tIndices4Vf[0]
            if ii <= i2_target and ii + di > i2_target:
                ax2use = gsFig2use.axes[iSide]
                if pOpts.PMT.wideband_Planck_Boolean:
                    ff = gg_out.fit
                    yy = gg_out.V_data*1e3
                    dww = (dataSet.wavelengths2use[1]-dataSet.wavelengths2use[0])*1e9
                    ax2use.plot(ff.wavelengths_for_Vdense*1e9,ff.fit_Vdense*1e3,'-',color=color_Planck_smooth,zorder=-100)
                    # ax2use.errorbar(dataSet.wavelengths2use*1e9,gg_out_old.fit.fit_V,xerr=np.abs(dww/2),fmt='g.')
                else:
                    yy = gg_out.I_corr*1e-12
                    dy = gg_out.dI_corr*1e-12
                if 0:#n_datasets == 1:
                    ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o',color=transition_color)
                else:
                    ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o')
                # pdb.set_trace()
                if pOpts.PMT.wideband_Planck_Boolean:
                    c_data = ax2use.lines[-1].get_color()
                    for ii in np.r_[0:len(yy)]:
                        xx = dataSet.wavelengths2use[ii]*1e9+[-dww/2,dww/2]
                        y1 = yy[ii]
                        y2 = ff.fit_V[ii]*1e3
                        y3 = gg_out.fit.fit_V[ii]*1e3
                        ax2use.plot(xx, [y1,y1],color=c_data)
                     #   ax2use.plot(xx, [y2,y2],'b')
                        # ax2use.plot(xx, [y3,y3],'c--')
                        ax2use.plot(np.mean(xx),y3,'.',color=color_Planck,zorder = 100)
                else:
                    if not(show_V_data_Boolean):
                        ax2use.plot(gg_out.fit.wvDense*1e9,gg_out.fit.fitDense*1e-12,'-',color=color_Planck)#color=plt.gca().lines[-1].get_color())#,color=transition_color)
        if 1:
            tt = np.array(tt)
            e2plot=  ee[i2plot//di]
            T2plot = TT[i2plot//di]
            w2plot = dataSet.wavelengths2use
            # wavelengths_for_Vdense*1e9,ff.fit_Vdense*1e3
            I2plot = I_corr_list[i2plot//di]
            b1 = np.mean(ee)
            b1_uncert = np.mean(de)
                
            print('Fit shown is from t = %.2f %s' % (tt[i2plot//di]/tScale, tUnits2))
            print('emissivity = %.2f +- %.2f' % (de[i2plot//di], de[i2plot//di]))
            print('T = %i +- %i' % (TT[i2plot//di], dT[i2plot//di]))
        
            plt.gcf().sca(gsFig2use.axes[iSide+2])
            plt.errorbar(tt/tScale, ee, yerr=de,marker='.')
            plt.ylabel("Rel. Emissivity")
            plt.xlabel("Time (%s)" % tUnits1)
            plt.xlim([t/tScale if t!=None else t for t in tlim])
            plt.ylim(pOpts.PMT.em_limits)
            # plt.ylim(0, )
            
            plt.gcf().sca(gsFig2use.axes[iSide+4])
            plt.errorbar(tt/tScale, TT, yerr=dT,marker='.')
            color =  plt.gca().lines[-1].get_color()
            if n_datasets == 1:
                color = 'r'
            if 1:
                plt.plot(dataSet.tt_f/tScale, T1color_f,color=color ,zorder = 100)
            plt.ylabel("Temperature (K)")
            plt.xlabel("Time (%s)" % tUnits1)
            plt.xlim([t/tScale if t!=None else t for t in tlim])
            plt.ylim(pOpts.PMT.Tlimits)
              
            ax = plt.gcf().sca(gsFig2use.axes[iSide])
            if 0: # DEBUGGING NEEDED
                    #        wwDense = np.linspace(np.min(w2plot),np.max(w2plot),100)
         #              fit2plot = TwoParamPlanckFunction(wwDense, e2plot, T2plot)
                fit2plot = gg_out.fit.fit_Vdense # gg_out.fitDense
                wwDense = gg_out.fit.wavelengths_for_Vdense #gg_out.wwDense
                ax.plot(wwDense*1e9, fit2plot*1e-12,color = plt.gca().lines[-1].get_color())
                # ax.plot(w2plot*1e9, I2plot*1e-12,'o')
            plt.ylabel('I corr. (kW sr$^{-1}$ m$^{-2}$ nm$^{-1}$)')
            plt.xlabel('Wavelength (nm)')
            plt.title('%i param fit: t = %.2f us,\n T = %i +- %i, \n emissivity = %.2f +- %.2f' 
                      % (nParams, tt[i2plot//di]/tScale, T2plot, dT[i2plot//di], ee[i2plot//di], de[i2plot//di]),fontsize=10)

        
            dTdt_i_param = np.gradient(TT)/np.gradient(tt)
            # dTdt_i_param_f = filter_timeseries(dTdt_i_param,dataSet.n2smooth,pOpts.timeLimits.filter_type)

            plt.gcf().sca(gsFig2use.axes[iSide+6])
            # pdb.set_trace()
            plt.errorbar(dTdt_i_param*tScale, TT, yerr=dT,marker='.')
            if 1:
                plt.plot(dTdt_f*tScale, T1color_f, color = color,zorder = 100)
            plt.ylabel("Temperature (K)")
            plt.xlabel("dT/dt (K/%s)" % tUnits1)   
            plt.ylim(pOpts.PMT.Tlimits)
            plt.xlim(pOpts.PMT.dTdt_limits)
        text4title = '%i-param Planck Fits, %s, %s GPa' %(nParams,pOpts.sample.material, pOpts.sample.pressure)
        plt.suptitle(text4title)
        return()

    '''
    Find side, load data 
    '''
    fileI = dataset_all.fileI
    metadata = dataset_all.metadata
    dataSet = getattr(dataset_all,attr2use)
    calibrations = dataset_all.PMT_calibrations
    processed_Wlamp = getattr(calibrations.Wlamp,dataSet.side)    
    dataSet.wavelengths2use = getattr(calibrations.wavelength, dataSet.side).wavelengths[dataSet.Ch2use]
    if dataSet.side == 'Left':        
        #calibrations = calibrationsBothSides.L
        iSide = 0
        # if hasattr(calibrations.WlampFileOpts,'LeftPMT'):
        #     calibration_PMT = calibrations.WlampFileOpts.LeftPMT # September 2022
        # else:
       # calibration_PMT = calibrations.WlampFileOpts #Pre september 2022
    elif dataSet.side == 'Right':
        # calibrations = calibrationsBothSides.R
        iSide = 1
        # if hasattr(calibrations.WlampFileOpts,'RightPMT'):
        #     calibration_PMT = calibrations.WlampFileOpts.RightPMT # September 2022
        # else:
      #  calibration_PMT = calibrations.WlampFileOpts #Pre september 2022
    else:
        raise Exception('side must be Right or Left.')

    dataSet.folder = fileI.folder
    dataSet.fname = '%s_%sPMT.json'%(fileI.fnameRaw, dataSet.side)
    dataSet.label = fileI.fnameRaw[-3:]

    # if calibrations.WlampFileOpts.fname == '': #Since September 2022
    #     calibrations.WlampFileOpts.fname = '%s_%sPMT.json'%(calibrationsBothSides.fileI.fnameRaw, dataSet.side)

  #  print('Processing file %s with W lamp file %s ...' %
   #       (dataSet.fname, calibrations.WlampFileOpts.fname))
   # 
    jData = loadPicoScopeDataJSON(dataSet.folder,dataSet.fname)
    if 0: #MORE CODING NEEDED
        gLoop = calibrations.groundLoopFileOpts
        if gLoop != []:
            jData_gLoop = loadPicoScopeDataJSON(gLoop.folder, gLoop.fname)
            if jData_gLoop.timeIntervalns != jData.timeIntervalns or jData_gLoop.n_at != jData.n_at:
                raise Exception('Time points for ground loop data and file data must be equal.')
            appx_I_factor =jData.Vbank/jData_gLoop.Vbank
            V2subtract_repAvg = jData_gLoop.VrepAvg*appx_I_factor
            V2subtract_timeAvg = jData_gLoop.VtimeAvg*appx_I_factor
        '''
        Subtract ground loop electrical pickup
        '''        
        if gLoop != []:           
            jData.VrepAvg -= V2subtract_repAvg
            jData.VtimeAvg -= V2subtract_timeAvg
            
    if dataSet.edgeCh_shows_ground_loop_Boolean:
        if (dataSet.side == 'Left') or (date_summation(fileI.fnameRaw) > 2023.216): # After Feb 19, 2022, when RightPMT was changed
            iEdge = 6
        else:
            iEdge = 0
        jData.VrepAvg -= jData.VrepAvg[iEdge]
        jData.VtimeAvg -= jData.VtimeAvg[iEdge]
#    jDataWlamp = loadPicoScopeDataJSON(calibrations.WlampFileOpts.folder, calibrations.WlampFileOpts.fname)
    
    dlog10gain_over_deltaV = 2/380 #slope of semilog plot for  H7260-20 in Hamamatsu spec sheet, Fig 2
  #  dlog10gain_over_deltaV = 1.325/200 # Measured in the range 500-700 V in 2022-9-12_LED_for_nonlinearity_Right_loglog.pdf
    dlog10gain_over_deltaV = 1/200 # Empirical from 2022-9-12_W-mini-coil_251_RightPMT.json
    dlog10gain_over_deltaV = 1/140 # Empirical from average of left and right side of analyze_TR_Inconel2_The-Mistake_2022Oct20_GainScan_for_RSI.py
    dlog10gain_over_deltaV = 1/170 # TheBlowout/2023Jun3_175GPa_2us.py gain scan

 #   processed_Wlamp.V_average_corrected = copy.copy(processed_Wlamp.V_average)
    dataSet.emissivity_correction_Vdata_by_Vlamp  = 1
    
    print('Date is', date_summation(fileI.fnameRaw))
    if date_summation(fileI.fnameRaw) > 2022.755:#.745:# After Sept 9, 2022 
        Vbank = metadata.Vbank_write
        if 1: #Correct for different apertures
            a = metadata.aperture_diameter
            b = processed_Wlamp.aperture_diameter
            #print('ab',a,b)
            if a != b:
                print('WARNING in processPMT.py: Correcting for %.1fx difference in aperture diameter between data and Wlamp.' %(a/b))
#                processed_Wlamp.V_average_corrected = list(np.array(processed_Wlamp.V_average_corrected )*(a/b)**2)
                dataSet.emissivity_correction_Vdata_by_Vlamp *= (a/b)**2
            a = metadata.focusing_lens_fLength
            b = processed_Wlamp.focusing_lens_fLength
            # print('a',a,'b',b,'fLengths')
            if a != b:
                print('WARNING in processPMT.py: Correcting for %.1fX difference in focusing lens focal length between data and Wlamp.' % (a/b))
                dataSet.emissivity_correction_Vdata_by_Vlamp *= (b/a)**2
            
    else: # Before Sept 1, 2022
    ## HACKY
        Vbank = jData.Vbank
        metadata.Vbias_PMT_LeftRight = jData.Vbias_PMT_LeftRight
        # Vbias_PMT_LeftRight
        if hasattr(jData,'pulse_duration'):
            metadata.pulse_duration = jData.pulse_duration
        else:
            metadata.pulse_duration = 1e-6
        if hasattr(jData,'nRepsShutterClosed'):
            metadata.nHeatingReps = jData.nReps4scope-jData.nRepsShutterClosed
        else:
            metadata.nHeatingReps = 1
            print('WARNING in _process_PMT: guessing that nHeatingReps = 1')
#        print(metadata.__dict__)
        
    if 1: #Correct for delta V_PMT
        # if hasattr(fileI,'metadata'):
        #     a = metadata.Vbias_PMT_LeftRight
        #     b = metadata.Vbias_PMT_LeftRight
        a = jData.Vbias_PMT_LeftRight
        #b = jDataWlamp.Vbias_PMT_LeftRight
        b = processed_Wlamp.Vbias_PMT
        if np.abs(a[iSide]-b)/a[iSide] > 0.02: # if 2% different
            Delta = a[iSide]-b
            print('WARNING in processPMT.py: Correcting for Vbias_{data}-Vbias_{Wlamp} = %i - %i = %i V by the formula Wlamp *= 10**(Delta * %.3f)' % (a[iSide],b, Delta,dlog10gain_over_deltaV))
          #  input('Press any key to continue.')
            dataSet.emissivity_correction_Vdata_by_Vlamp *= 10**(Delta*dlog10gain_over_deltaV)
     
    print('Vbank = %.1f V' % jData.Vbank)    

    ''' 
    Raw data 
    '''
    # ChMaxPlusOne = 7
    # Ch2use = np.r_[0:ChMaxPlusOne] #Programmming needed to relax assumption of 8 Ch with 8th chan =  trig
    
    if pOpts.PMT.raw:
        cc_rainbow = rainbow4plotting(7)
        for figure_row in [0,1]:
            plt.figure(PMTemp_gsFigs["PMT_raw"].figN)
            plt.gcf().sca(PMTemp_gsFigs["PMT_raw"].axes[iSide+figure_row*2])
            for i in np.r_[0:7]:#dataSet.Ch2use:
                if i == 0:
                    color4dataset = None
                else:
                    color4dataset =plt.gca().lines[-1].get_color()
                if figure_row == 0: #One color for each dataset
                    color = color4dataset
                    xlim = (None,None)
                else: #One color per channel
                    # print('i',i)
                    # quit()
                    color = cc_rainbow[i]
                    dd = metadata.pulse_duration /tScale
                    xlim = (-0.1*dd, dd*2)
                plt.plot(jData.time/tScale,jData.VrepAvg[i]*1e3,color=color)
                plt.xlim(xlim)

                #if gLoop != []:
                #    plt.plot(jData.time*1e6, V2subtract_repAvg[i]*1e3)#,color=c)
            plt.xlabel('Time (%s)' % tUnits1)
            plt.ylabel('Voltage (mV)')
        plt.suptitle('PMT Raw, %s, %s GPa' %(pOpts.sample.material, pOpts.sample.pressure))

    '''
    V vs t
        - V vs t
        - V^(1/4) vs. t 
        - dV^(1/4)/dt vs. V^(1/4)
        - Two parameter Planck fits to plateau on melting and on freezing
    '''    
    Vavg = np.mean(jData.VrepAvg[dataSet.Ch2use,],axis=0)
    if pOpts.autoAnalysisBoolean:
        minV2process = 2e-3
        #print(Vavg)
        ii = np.where(Vavg < -minV2process)[0]
        dataSet.tIndices4Vf = ii
        if len(ii) == 0:
            print('WARNING in _process_PMT.py: no time indices found where |Vavg| is greater than %.1f mV' % (minV2process*1e3))
        a,b = jData.time[ii[0]],jData.time[ii[-1]]
        dataSet.timeRange2analyze = [a,b]
        nT = pOpts.timeLimits.nTimeSegmentsForSmoothing
        print('Auto Analsyis, smoothing to %i time segments within data above noise floor.' % nT)
        dataSet.t2smooth = (b-a)/nT
        pOpts.timeLimits.t_limits4plot = np.array([a-dataSet.t2smooth,dataSet.t2smooth+b])
        print('timeRange2analyze is %i to %i %s' %(a/tScale, b/tScale, tUnits2))
        print('t2smooth is %i %s'%(dataSet.t2smooth/tScale, tUnits2) )
        # print('t_limits4plot = %i to %i' % pOpts.timeLimits.t_limits4plot*1e6)
        #print('tIndices4Vf',dataSet.tIndices4Vf)
    
    if dataSet.timeRange2analyze == []:
        dataSet.timeRange2analyze = jData.time[0],jData.time[-1]

    a, b = dataSet.timeRange2analyze
    dataSet.tIndices4Vf = np.where((jData.time >a)&(jData.time < b))[0]
        #print('tIndices4Vf',dataSet.tIndices4Vf)
        #quit()

    def fit_Planck_one_time_window(timeRange4Fit,metadata):
        '''Fit Planck'''
        a,b = timeRange4Fit[0], timeRange4Fit[-1]
        t_pixel_range = np.where((jData.time >a)&(jData.time < b))[0]
        if pOpts.PMT.emissivityByHand_Boolean:
            eGuessOrFix = pOpts.PMT.emissivityByHand_Value_LeftRight[iSide]
            nParams = 1
        else:
            eGuessOrFix = 0.5
            nParams = 2
        # if pOpts.PMT.emissivityByHand_Boolean:
        #     OneTimeWindow.e = pOpts.PMT.emissivityByHand_Value_LeftRight[iSide]
        #     OneTimeWindow.sigma_e = 0
        gg_in = greybody_inputs(dataSet,calibrations,t_pixel_range,jData,processed_Wlamp,metadata,nParams,eGuessOrFix,pOpts)
        gg_out = greybody_fit_and_intensity_narrowband(gg_in)
        if pOpts.PMT.wideband_Planck_Boolean:
            gg_out_old = gg_out
            gg_out = greybody_fit_and_intensity_wideband(gg_in)
        #plt.gcf().sca(gsFig2use.axes[iAx0+iPlot])
        ax2use = gsFig2use.axes[iPlot+iSide]
        if identify or pOpts.PMT.PlanckFitWhenNoPlateau_Boolean:
            if pOpts.PMT.wideband_Planck_Boolean:
                ax2use.set_ylabel('$V$ (mV)')
                ax2use.set_xlabel('Wavelength (nm)')
                ff = gg_out.fit
                yy = gg_out.V_data*1e3
                dww = (dataSet.wavelengths2use[1]-dataSet.wavelengths2use[0])*1e9
                ax2use.plot(ff.wavelengths_for_Vdense*1e9,ff.fit_Vdense*1e3,'-',color=color_Planck_smooth,zorder=-100)
                # ax2use.errorbar(dataSet.wavelengths2use*1e9,gg_out_old.fit.fit_V,xerr=np.abs(dww/2),fmt='g.')
                if 0:#n_datasets == 1:
                    ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o',color=transition_color)
                else:
                    ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o')
                c_data = ax2use.lines[-1].get_color()
                for ii in np.r_[0:len(yy)]:
                    xx = dataSet.wavelengths2use[ii]*1e9+[-dww/2,dww/2]
                    y1 = yy[ii]
                    y2 = ff.fit_V[ii]*1e3
                    y3 = gg_out.fit.fit_V[ii]*1e3
                    ax2use.plot(xx, [y1,y1],color=c_data)
                 #   ax2use.plot(xx, [y2,y2],'b')
                    # ax2use.plot(xx, [y3,y3],'c--')
                    ax2use.plot(np.mean(xx),y3,'.',color=color_Planck,zorder = 100)
            else:
                ax2use.set_ylabel('I$_{\mathrm{corr}}$ (kW sr$^{-1}$ m$^{-2}$ nm$^{-1}$)')
                ax2use.set_xlabel('Wavelength (nm)')
                yy = gg_out.I_corr*1e-12
                dy = gg_out.dI_corr*1e-12
                ## READY TO DEPRECATE THIS OPTION:
                if show_V_data_Boolean: 
                    rr = gg_out.V_data/gg_out.I_corr *-1e15
                    yy *= rr #mV
                    dy *= rr #mV
              #  plt.plot(dataSet.wavelengths2use*1e9,gg_out.I_corr*1e-12,'o')
                # ax2use.errorbar(dataSet.wavelengths2use*1e9,yy,yerr=dy,xerr=None,fmt='o-')
                # ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o')
                if 0:#n_datasets == 1:
                    ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o',color=transition_color)
                else:
                    ax2use.plot(dataSet.wavelengths2use*1e9, yy, 'o')
                if not(show_V_data_Boolean):
                    ax2use.plot(gg_out.fit.wvDense*1e9,gg_out.fit.fitDense*1e-12,'-',color=color_Planck)#color=plt.gca().lines[-1].get_color())#,color=transition_color)
            ## HACKY way to save info
            gg_out.fit.V_data = gg_out.V_data 
            gg_out.fit.wavelengths2use = dataSet.wavelengths2use
            gg_out.fit.timeRange4Fit = timeRange4Fit
            ###
        else:
            ax2use.plot([],[]) # to advance color
        print('%sPMT' % dataSet.side)
        print('Fit %.1f-%.1f %s' %(a/tScale, b/tScale, tUnits2))
        print('T = %i +- %i K' % ( gg_out.fit.T,gg_out.fit.sigma_T))
        print('e = %.2f +- %.2f' % ( gg_out.fit.e, gg_out.fit.sigma_e))
       # print('next color ',  next(plt.gca()._get_lines.prop_cycler)['color'])
        return(gg_out.fit)

    if pOpts.PMT.Vt_Boolean:
        gsFig2use, iAx0 = useAxes(PMTemp_gsFigs["PMT_Vt"])

        text4title = 'PMT V(t), %s, %s GPa' %(pOpts.sample.material, pOpts.sample.pressure)
        
        ''' V vs t '''
        plt.gcf().sca(gsFig2use.axes[iSide])
        a, b = dataSet.timeRange2analyze
        ii1 = np.where((a < jData.time) & (jData.time < b))
        plt.plot(jData.time[ii1]/tScale,1e3*Vavg[ii1])#,'k')
        # plt.ylabel('V$_\mathrm{avg}$ (V)')
        plt.ylabel('$V$ (mV)')
        plt.xlabel('Time (%s)' % tUnits1)
        tlim = pOpts.timeLimits.t_limits4plot
        plt.xlim([t/tScale if t!=None else t for t in tlim])
        plt.suptitle(text4title)
        
        ''' V^(1/4) vs t '''
        ii2 = np.where((a < jData.time) & (jData.time < b))
        if len(ii2[0]) == 0:
            raise Exception('No data found in range timeRange2analyze for file %s' % dataSet.fname)
        plt.gcf().sca(gsFig2use.axes[2+iSide])
        ## Switch units from s to us or ms
        t1 = jData.time[ii2]/tScale #us
        y1 = np.abs(Vavg[ii2])**(1/4)
        plt.plot(t1,y1,color = [0.7, 0.7, 0.7],zorder = -40)
        dataSet.n2smooth = int(np.max((int((dataSet.t2smooth/(jData.timeIntervalns*1e-9)/2))*2+1, 3)))
        y1f = filter_timeseries(y1,dataSet.n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
        ll, = plt.plot(t1,y1f,'-',label = dataSet.label)
        plt.ylabel('$-V^{1/4}$')
        plt.xlabel('Time (%s)' % tUnits1)
        if pOpts.PMT.label_curves_Boolean:
            plt.legend(fontsize = 9)
        plt.xlim([t/tScale if t!=None else t for t in tlim])

        ''' dV^(1/4)/dt vs. V^(1/4)'''
        plt.gcf().sca(gsFig2use.axes[4+iSide])
        dydx = np.gradient(y1f)/np.gradient(t1)
        dydxf = filter_timeseries(dydx,dataSet.n2smooth,pOpts.timeLimits.filter_type)
        if 1:#dataSet.identify_Tm or dataSet.identify_Tf:# or 1:
            plt.plot(dydx,y1f, color = [0.7, 0.7, 0.7], zorder=-40)
            plt.plot(dydxf,y1)


    OneTimeWindow = []
    sign = -1
    iPlot = 6
    identify = dataSet.identify_Tm

    if pOpts.PMT.fit_vs_time:
        
        '''Load results into dataSet to be saved later'''
        dataSet.tt_f = jData.time[ii2]
        dataSet.Vavg = Vavg[ii2]
        dataSet.V14 = y1
        dataSet.V14f = y1f
        dataSet.dV14fdt = dydx
        dataSet.dV14fdtf = dydxf
        dataSet.LampCalibrationVoltages = processed_Wlamp.V_average

        '''
        Find plateaus
        - if user asks for identify routine, then search for local mins and maxs in dy/dt where y is a proxy for temperature
        - search first during cooling, and second during heating
        - if plateau is found during cooling, mark on plots in cyan and save fit as OneTimeWindow
        - if plateau is found during heating, mark on plots in blue and save fit as OneTimeWindow
        '''
        
        # time_peak_intensity = metadata.pulse_duration  + 0.4e-6
        time_peak_intensity = dataSet.tt_f[np.argmin(dataSet.Vavg)]

        for direction in ['cool','heat']:
            ax2use = gsFig2use.axes[4+iSide]
    #        plt.gcf().sca(gsFig2use.axes[iAx0+2])
            if direction == 'heat':
                identify = dataSet.identify_Tm
               # iDir = np.where(dydx>0)[0] 
                iDir = np.where(jData.time[ii2] < time_peak_intensity)[0]
                height = pOpts.PMT.dJdt_Tm
                transition_color = color_melt
                sign = -1
                iPlot = 6
                dataSet.PlanckFitMelt = PlanckFit() # initialize
            else:
                identify = dataSet.identify_Tf
               # iDir = np.where(dydx<0)[0] 
                iDir = np.where(jData.time[ii2] > time_peak_intensity)[0]
                height = pOpts.PMT.dJdt_Tf
                transition_color = color_freeze
                sign = 1
                iPlot = 6
                dataSet.PlanckFitFreeze = PlanckFit()
            #Option to automatically find dJdt_Tm and _Tf:
            if height == []:
                height = np.mean(dydxf[iDir])/3
            if identify and pOpts.PMT.enable_identifys:
                # Debugging option
                # if direction == 'cool':
                #     plt.figure()
                #     print(sign,'dydx[iDir]',sign*dydx[iDir])
                #     plt.plot(y1f[iDir],dydxf[iDir],'r.')
                #     plt.show()   
                #     quit()
                # End debugging option
                peaks, props4 = signal.find_peaks(sign*dydxf[iDir], prominence=height,
                                                  distance = 1*dataSet.n2smooth)
                ii = iDir[peaks]
                # ms = 6
                # if n_datasets == 1:
                ms = 10
                ax2use.plot( dydxf[ii],y1f[ii],'.',color=transition_color, ms = ms,zorder=-100)
                dataSet.I14m = np.mean(y1f[ii])
                ax2use.set_ylabel('-V$^{1/4}$')
                ax2use.set_xlabel('-dV$^{1/4}$/dt  (V$^{1/4}$/%s)' % tUnits1)
                
                if len(peaks) > 0:
                    if 1: #Assume first peak
                        peaks = peaks[0]
                    else: #average in case of multiple peaks
                        peaks = int(np.mean(peaks))
                    tId_us = t1[iDir[peaks]] #us
                    ax2use = gsFig2use.axes[2+iSide]
    #                plt.gcf().sca(gsFig2use.axes[iAx0+1])
                    dt = dataSet.t2smooth/tScale/2
                    ii = np.where((tId_us-dt < t1) & (t1 < tId_us+dt))
                    ax2use.plot(t1[ii],y1f[ii],'-',color =transition_color,lw=4,zorder=-100)
                    
                    ii = np.where((tId_us - dt < jData.time /tScale) & (jData.time/tScale < tId_us+dt))
                    tt = jData.time[ii]
                    timeRange4Fit = [tt[0],tt[-1]]
                    gsFig2use.axes[iSide].plot(tt/tScale,Vavg[ii]*1e3,'-',color = transition_color,lw=4,zorder=-100)
                    '''Fit Planck'''
                    fff = fit_Planck_one_time_window(timeRange4Fit,metadata)
                    # Save or overwrite OneTimeWindow if plateau is found. "heat" fit overwrites "cool" fit.
                    OneTimeWindow = fff
                    if direction == 'heat':
                        dataSet.time_m = timeRange4Fit
                        dataSet.PlanckFitMelt = fff
                    else:
                        dataSet.time_f = timeRange4Fit
                        dataSet.PlanckFitFreeze = fff
                else:
                    print('%s plateau not found below %f in dV^(1/4)/dt' % (direction, height))
        #else:
    ''' Generate OneTimeWindow if still empty'''
    if OneTimeWindow == []:
        # Perform a single two-parameter Planck fit even if no melting plateau
        #if direction == 'heat':
        if dataSet.PlanckFitWhenNoPlateau_trange == []:
            '''Integrate all time, then fit'''
            OneTimeWindow = fit_Planck_one_time_window(t1*tScale,metadata)
            tt = jData.time
        else: 
            '''Integrate user-defined time range, then fit'''   
            t4fit =dataSet.PlanckFitWhenNoPlateau_trange
            OneTimeWindow = fit_Planck_one_time_window(t4fit,metadata)
            ii = np.where((t4fit[0] < t1*tScale) & (t1*tScale < t4fit[-1]))[0]
            # Warning: do NOT use plt.gfc().sca(...), because it often seems to increment color cycle
            gsFig2use.axes[2+iSide].plot(t1[ii],y1f[ii],'-',color=color_melt)
            tt = jData.time[ii]
        if dataSet.saveOneFitAsMeltPlateau:
            dataSet.time_m = [tt[0],tt[-1]]
            dataSet.PlanckFitMelt = OneTimeWindow
    
    # Extract
    dataSet.OneTimeWindow = OneTimeWindow
  
    if 0:#dataSet.identify_Tm == False and dataSet.identify_Tf == False:
        gsFig2use.axes[2+iSide].plot([], []) # to advance the color

    ''' One- and two-parameter Planck fits at each time '''
    if pOpts.PMT.fit_vs_time:

        ''' One-color pyrometry '''
        if pOpts.PMT.OneColorPyrometry:
            gsFig2use,iAx0 = useAxes(PMTemp_gsFigs["OneColorPyrometry"])
            print('e = %.2f for one color pyrometry' % (OneTimeWindow.e))

            ''' T(t) '''
            plt.gcf().sca(gsFig2use.axes[iSide])
            a = dataSet.timeRange2analyze
            text4title = 'One-color pyrometry, %s, %s, %s GPa' %(pOpts.sample.DAC_name, pOpts.sample.material, pOpts.sample.pressure)
            plt.suptitle(text4title)
            T1color = T_OneColor(OneTimeWindow, dataSet, processed_Wlamp, jData, calibrations, pOpts)
            T1color_f = filter_timeseries(T1color,dataSet.n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
            if pOpts.photo.PMT_based_T_center:
                pOpts.photo.T_center = np.max(T1color_f)
            if pOpts.PMT.plot_unfiltered_Boolean:
                plt.plot(dataSet.tt_f /tScale,T1color,color = [0.7, 0.7, 0.7],zorder = -10)        
            ll, = plt.plot(dataSet.tt_f /tScale,T1color_f,'-',label = dataSet.label)
            if pOpts.PMT.label_curves_Boolean:
                plt.legend(fontsize = 9)
            
            # Use plateau times found in V(t) analysis
            i3Melt = []; i3Freeze = []
            if len(dataSet.time_m) > 0:
                a,b = dataSet.time_m
                i3Melt = np.r_[np.argmin(np.abs(dataSet.tt_f -a)):np.argmin(np.abs(dataSet.tt_f -b))]
            if len(dataSet.time_f) > 0:
                c,d = dataSet.time_f                
                i3Freeze = np.r_[np.argmin(np.abs(dataSet.tt_f -c)):np.argmin(np.abs(dataSet.tt_f -d))]
            if 0: #Option to plot blue and cyan color on T(t)
                plt.plot(dataSet.tt_f [i3Melt]/tScale,T1color_f[i3Melt],color_melt)
                plt.plot(dataSet.tt_f [i3Freeze]/tScale,T1color_f[i3Freeze],color_freeze)
            plt.ylabel('Temperature (K)')
            plt.xlabel('Time (%s)'% tUnits1)
            plt.xlim([t/tScale if t!=None else t for t in tlim])
            # if pOpts.sample.pressure ==0 and 'Tm_literature' in pOpts.sample.__dict__:
            #     a = pOpts.sample.Tm_literature
            #     trange = gsFig2use.axes[iAx0].get_xlim()
            #     plt.plot(trange,[a,a],'k-')
            if pOpts.PMT.sequenceOfPDFsBoolean:
                aa = pOpts.PMT.Tlimits4sequence
                bb = list(np.array(pOpts.PMT.timeLimits4sequence) /tScale) 
                if aa != []:
                    plt.ylim(aa) 
                if bb != []:
                    plt.xlim(bb)
            if pOpts.PMT.Tlimits != []:
                plt.ylim(pOpts.PMT.Tlimits)

            '''dT/dt vs T'''
            dTdt = np.gradient(T1color_f)/np.gradient(dataSet.tt_f)
            plt.gcf().sca(gsFig2use.axes[iSide+2])
            # print(iSide*2 +1)
            # print(iAx0 +1)
            # quit()
            plt.xlabel('$dT/dt$ (K/%s)' % tUnits1)
            plt.ylabel('Temperature (K)')

            dTdt_f = filter_timeseries(dTdt,dataSet.n2smooth,pOpts.timeLimits.filter_type)
            if pOpts.PMT.plot_unfiltered_Boolean:
                plt.plot(dTdt*tScale,T1color_f,color=[0.7, 0.7, 0.7], zorder=-10)
            plt.plot(dTdt_f*tScale,T1color_f)
            # if 0:
            #     plt.plot(T1color_f[i3Melt],dTdt_f[i3Melt]*tScale,'c--',lw = 1)
            #     plt.plot(T1color_f[i3Freeze],dTdt_f[i3Freeze]*tScale,'b--',lw = 1)
            # plt.gca().invert_xaxis()
            if pOpts.PMT.Tlimits != []:
                plt.ylim(pOpts.PMT.Tlimits)
            # pdb.set_trace()
            # if 1: #Don't flip x axis
            if pOpts.PMT.dTdt_limits != [None,None]:
                plt.xlim(pOpts.PMT.dTdt_limits)
            # else:
            #     if pOpts.PMT.dTdt_limits != [None,None]:
            #         plt.xlim(np.flipud(pOpts.PMT.dTdt_limits))
            #     else: # ensure flipped x-axis
            #         xlim = plt.gca().get_xlim()
            #         plt.xlim(max(xlim),min(xlim))

        #Return information
            dataSet.T1color = T1color
            dataSet.T1color_f = T1color_f
            dataSet.dTdt = dTdt
            dataSet.dTdt_f = dTdt_f
        '''Two-parameter Planck'''
        if pOpts.PMT.TwoParamPlanckBoolean:
            plot_Planck_fits_vs_time(PMTemp_gsFigs["TwoParamPlanck"],2)
            
        '''One-parameter Planck'''
        if pOpts.PMT.OneParamPlanckBoolean:   
            if pOpts.PMT.emissivityByHand_Boolean:
                e = pOpts.PMT.emissivityByHand_Value_LeftRight[iSide]
            else:
                e = OneTimeWindow.e
                if 0: # force emissivity < 1
                    e = np.min((e,1))
            plot_Planck_fits_vs_time(PMTemp_gsFigs["OneParamPlanck"], 1, eGuessOrFix=e)
           
    return()

if __name__ == "__main__":
    processingOptions= JouleHeatingProcessingOptions(
        timeLimits = timeLimitOptions(
        processPMT_Boolean = True,
        PMT = PMT_options(
            raw=1,
            TwoParamPlanckBoolean=0,
            OneParamPlanckBoolean=0,
            OneColorPyrometry=1,
            enable_identifys=1,
            PlanckFitWhenNoPlateau_Boolean = True,
            dJdt_Tm = 0.01, dJdt_Tf = 0.1,
            )
        )
        )

    baseFolder = '/Users/Zack_user/'
    dataFolder = baseFolder + '/Google Drive/Data/Pulsed_resistive_heating/Data/Fe/'
    dataFolder = "G:\Shared drives\PMT Temperature Table\outputs\\LED\\"
    dataFolder = "/Volumes/GoogleDrive/Shared drives/PMT Temperature Table/outputs/LED/"

    processingOptions.sample = sampleInfo(DAC_name = 'LED') 
    ss = processingOptions.sample

    OneDataSet = PicoScopeFileOptions( fileI = fileInfo(ss, dataFolder, file_number = 2, date = '2021-12-10'),
                           LeftPMTBoolean = False,
                           RightPMT = PMTempFile(identify_Tm = False, 
                            timeRange2analyze = [0.5e-6, 10e-6], 
                            t2smooth = 0.5e-6,
                            lanckFitWhenNoPlateau_trange = [1e-6, 5e-6], #use empty set for entire range
                            ), 
                           Electrical = ElectricalFile())
    ############# CALIBRATIONS ########
    ## Radiance ###
    
    T_Ribbon_PS16 = 2730
    T_Ribbon_PS16 = 2692
    WR = PMTempFile(dataFolder,"2021-12-10_LED_001_RightPMT.json",side='Right',
                    calibration_temperature=3000,calibration_emissivity = 0.5)
    WL = PMTempFile(dataFolder,"data.json",side='Left',
                    calibration_temperature=3000,calibration_emissivity = 0.5)

    ## Wavelength ####
    wvR = [[0, 6],[9.57913988e-07, 4.43207416e-07]] 
    wvL = [[0, 7],[500e-9, 900e-9]]

    calibrations = bothSideCalibrations(
        R = PMTempCalibrations(WlampFileOptions = WR, y=wvR,channels = np.r_[0:7], WlampTime2use = [2e-6,8e-6]),
        L = PMTempCalibrations(WlampFileOptions= WL, wvCal2interp=wvR,channels = np.r_[0:7]))

    PMTempAxes = initialize_PMTemp_gsFigs(processingOptions.PMT)
    plot_PMT_Temperature(OneDataSet.fileI, OneDataSet.RightPMT, calibrations, processingOptions, PMTempAxes)
    plt.show()
    plt.close('all')
