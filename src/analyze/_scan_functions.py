"""
Created on Mon Mar  7 18:34:03 2022

@author: Zack Geballe

Functions used to calibrate or test the PMT Table
- analyzeSamplePinholeScan is used for chromatic abberation testing
- analyze_MonoSource is used to scan a single color of light across the PMTs using a spectrometer motor
- plot_scan_Vavg is used in both of the above
- plot_spectrometer_calibration combines outputs from "analyze_MonoSource" 
to calibrate the wavelengths of a spectrometer

"""

import numpy as np
import matplotlib.pyplot as plt
from scipy.optimize import curve_fit
from scipy import interpolate
import copy
from matplotlib.ticker import (MultipleLocator, FormatStrFormatter,
                               AutoMinorLocator)

from analyze._process_I import findSamplePinhole, sort_two_lists, decorate_I_plot
#from _measurement_functions import *
from analyze._process_functions_general import sampleInfo, fileInfo, gsFig, date_summation
from analyze._process_Picoscope_functions import loadPicoScopeDataJSON
from ._measurement_functions import rainbow4plotting, identify_side4calibration, make_fname_spectrometer_calibration

def analyzeSamplePinholeScan(settings,processingOptions,calibrationsBothSides):
    side = identify_side4calibration(settings)
    if side == 'Left':
        calibrations = calibrationsBothSides.L
    else:
        calibrations = calibrationsBothSides.R
    colors = rainbow4plotting(nColors = 7)
    #Load json
    fname = '%s_%sPMT.json' % (settings.file.fnameRaw, side)
    jData = loadPicoScopeDataJSON(settings.file.folder,fname)
    
    nPositions = int(jData.nHeatingReps/jData.other.nRepsPerScanPosition)

    x2plot = []
    for iPosition in range(0,nPositions):
        fileInfo_forImage = copy.copy(settings.file)
        fileInfo_forImage.fnameRaw = '%s_%.3i' % (settings.file.fnameRaw, iPosition)
        findSamplePinhole(fileInfo_forImage, side, processingOptions.image, photoTypeInName ='heatPhoto')
        x2plot.append(processingOptions.image.centerOfLight)
        xlabel = 'Center of light (pixel)'
    
    
    ax = plot_scan_Vavg(jData,x2plot,calibrations,I_norm_Boolean =True)
    
    xlabel = ax.get_xlabel()
    decorate_I_plot(processingOptions,ax,xlabel,plot_title = fname)
    return()

def analyze_MonoSource(settings,side2cal):
    colors = rainbow4plotting(nColors = 7)
    #Load json
    fname = '%s_%sPMT.json' % (settings.file.fnameRaw, side2cal)
    jData = loadPicoScopeDataJSON(settings.file.folder,fname)
    ww = jData.SpectrometerMotorPositions
    print('Fitting %s' % fname)
    
    plot_scan_Vavg(jData,x2plot = ww)
    
    centersOfGravity = []
    iSignal = []
    iChAboveBackground = [] #Chs with signal above background noise * 2
    iChFitted = [] 
        
    for i in range(0,jData.nCh-1):
        centersOfGravity.append(np.sum(jData.sourceWavelength*jData.VtimeAvg[i,:])/np.sum(jData.VtimeAvg[i,:]))
        noise = np.mean(jData.VtimeAvg[:-1,:])
        iSignal.append(list(np.where(jData.VtimeAvg[i,:]<noise*2)[0]))
        if len(iSignal[-1])>0:
            iChAboveBackground.append(i)
       # plt.plot(centersOfGravity[-1],0,'k*')
    if side2cal == 'Right':
        plt.xlabel('Acton nominal center (nm)')
    else:
        plt.xlabel('ThorLabs motor position (mm)')

    
    windowEdgesNM = []
    for iCh in iChAboveBackground:
        def squarePulse(y0_dy_x, x1, x2):
            y0 = y0_dy_x[0]
            dy = y0_dy_x[1]
            x = y0_dy_x[2:]
            dx = 1500e-9/settings.experiment.optics_and_lighting.grating_gPerMM #m (Full width of sloping region, which must be wide enough for curve_fit to optimize)
            y = np.ones(len(x))*y0
            for ii in range(len(x)):
                f1 = (x[ii] - (x1-0.5*dx))/dx
                f2 = (x[ii] - (x2+0.5*dx))/dx
                if (1 < f1) & (f2 <= 0):
                    y[ii] = dy
                else:
                    if (0 < f1) & (f1 <= 1):
                        y[ii] = dy*f1
                    if (0 < f2) & (f2 <= 1):
                        y[ii] = dy*(1-f2)
            return(y)
        
        V2fit = jData.VtimeAvg[iCh,:] #V
        dV_guess = np.min(V2fit) #V
        V0_guess = np.max(V2fit)
        ii = np.where((V2fit<0.4*(V0_guess-dV_guess)+dV_guess))[0]
#        ii = iSignal[i]
        w1_guess = ww[ii[0]] #m
        w2_guess = ww[ii[-1]] #m
        fixedParams = np.r_[V0_guess,dV_guess,ww]
        popt, pcov = curve_fit(squarePulse, fixedParams, V2fit,
                    p0=[w1_guess,w2_guess], maxfev=5000)
        
        if popt[0] > np.min(ww) and popt[1] < np.max(ww):
            iChFitted.append(iCh)
            windowEdgesNM.append(popt)
            fit = squarePulse(fixedParams, popt[0], popt[1])
            plt.plot(ww,fit*1e3,'--',color=colors[iCh])
            print('Fitted Ch %i' % (iCh))

    nn = '%s_%sPMT' %(settings.file.fnameRaw,side2cal)
    plt.tight_layout()
    plt.title('%s \n Source: %i nm \n' % (nn, jData.sourceWavelength*1e9),fontsize = 10)
    plt.savefig(settings.file.folder+nn+'.jpg')
    print('Saved',nn+'.jpg')
    #plt.show()
    
    return(iChFitted,windowEdgesNM)

def plot_spectrometer_calibration(settings, wwSource, MotorPosition2calibrate):
    side2cal = identify_side4calibration(settings)
    colors = rainbow4plotting(nColors = 7)
    windowEdgesList2 = []
    wSourcesList2 = []
    for i in range(7):
        windowEdgesList2.append([])
        wSourcesList2.append([])
    
    for wSource in wwSource:
        make_fname_spectrometer_calibration(settings,wSource)
        aaa = analyze_MonoSource(settings,side2cal = side2cal)
        iChFitted = aaa[0]
        for i in range(len(iChFitted)):
            windowEdgesList2[iChFitted[i]].append(list(aaa[1][i]))
            wSourcesList2[iChFitted[i]].append(wSource)
        
    gg = gsFig(figN = 10, figsize=(8, 4), nrows=1, ncols=2, 
        axes2skip=[5,11],wspace=0.5,hspace = 0.4,\
            left=0.1,bottom = 0.3,top = 0.95, right = 0.90,
            minor_tick_Boolean_xy = [False,True])  
    fig = gg.fig
    axx = gg.axes
    if side2cal == 'Right':
        xlabel  = 'Acton nominal center (nm)'
    else:
        xlabel = 'ThorLabs motor position (mm)'
    plt.axes(axx[0])
    plt.xlabel(xlabel)
    plt.ylabel('Source wavelength (nm)')
    plt.axes(axx[1])
    plt.ylabel('Interpolated wavelength (nm)')
    plt.xlabel('Channel number')
    plt.xticks(np.r_[0:8])
    EndPtsInterp = []
    centersInterp = []
    tt = MotorPosition2calibrate
    tt = tt*np.array([0.97,1,1.03])
    if settings.experiment.oscilloscopes.PMTBoolean_Left_Right_SecondRight[0]: #Left PMT
        Channels2fit = np.r_[1:5]
    else: #Right PMT
        if date_summation(settings.file.date) > 2023.216: # After Feb 19, 2022, when RightPMT was changed:
            Channels2fit = np.r_[0:6]
        else:
            Channels2fit = np.r_[0:7]
    for iCh in Channels2fit: #range(len(windowEdgesList2)):
        if len(wSourcesList2[iCh]) > 1:
            plt.axes(axx[0])
            for w, EndPts in zip(wSourcesList2[iCh],windowEdgesList2[iCh]):  
                plt.plot(np.array(EndPts),[w*1e9,w*1e9],'-o',color=colors[iCh])
            e2add = []
            for side in [0,1]:
                OneSideEndPts = np.array(windowEdgesList2[iCh])[:,side]
                f1 = interpolate.interp1d(OneSideEndPts,np.array(wSourcesList2[iCh])*1e9,fill_value = 'extrapolate', kind='linear')
                #xx = np.r_[]
                x1 = np.where(OneSideEndPts < MotorPosition2calibrate, OneSideEndPts, -np.inf).max()
                x2 = np.where(OneSideEndPts > MotorPosition2calibrate, OneSideEndPts, np.inf).min()
                xx = np.array([x1,x2])
                xx = np.where((xx == np.inf) | (xx == -np.inf), MotorPosition2calibrate, xx)
               # print('xx',xx)
                plt.plot(xx,f1(xx),'--',color=colors[iCh])
                e2add.append(f1(MotorPosition2calibrate).item())
                #plt.plot(tt[1],e2add[-1],'*',color=colors[iCh])
            EndPtsInterp.append(e2add)
            centersInterp.append(np.mean(e2add))
            plt.axes(axx[1])
            yy = centersInterp[-1]
#            yy = w*1e9
           # print('xy =',iCh,yy)
            print(yy)
            print(iCh)
#            plt.plot(iCh, yy, 'o',markersize = 15,color = colors[iCh])
            # print(EndPtsInterp)
            # import pdb
            # pdb.set_trace()
            plt.plot([iCh,iCh], EndPtsInterp[-1],'-o',color = colors[iCh])

    yy = axx[0].get_ylim()
   # import pdb
   # pdb.set_trace()
   # print(yy)
    xx = [MotorPosition2calibrate, MotorPosition2calibrate]
    axx[0].plot(xx,yy,'k--')
    axx[0].set_ylim(yy)
#    raise Exception('Test new save routine written below this line.')
    nn = '%s_%sPMT_Calibration' %(settings.file.fnameRaw,side2cal)
    plt.savefig(settings.file.folder+nn+'.jpg')
    print('Saved',nn+'.jpg')

    try:
        print('Fitting for motor position = %.1f...' % MotorPosition2calibrate)
      #  centersInterp = list(np.mean(EndPtsInterp,axis = 1))
        pp = np.polyfit(Channels2fit, centersInterp, 1) #linear fit n = 1
        wFit = np.polyval(pp,Channels2fit)        
        ch2use = [1,6]
        wFit_ch2use = np.polyval(pp, ch2use)
        print('wavelengths [%.3e, %.3e]' % (wFit_ch2use[0]*1e-9, wFit_ch2use[1]*1e-9))#m
        print('channels [%i, %i]' % (ch2use[0], ch2use[1]))
        plt.axes(axx[1])
        for ii in [-1,1]:
            plt.plot(Channels2fit, wFit+ii*pp[0]/2,'k--')
      #  plt.plot(Channels2fit, wFit,'k-')
     #   plt.plot(ch2use, wFit_ch2use,'ko')
        
    except:
        print('WARNING: fit failed in fns4scan.py')
    
    return()

def plot_scan_Vavg(jData,x2plot,calibrations= [],sortBoolean = True,I_norm_Boolean = False):
    VtimeAvg2use = []
    nPerPosition = jData.nRepsPerScanPosition
    for i in np.r_[0:np.shape(jData.VtimeAvg)[1]]:
        a = jData.VtimeAvg[:,i]
        if np.mod(i,nPerPosition)==0:
            VtimeAvg2use.append(a)
        else:
            VtimeAvg2use[-1] += a    
    jData.VtimeAvg = np.transpose(np.array(VtimeAvg2use))
        
    fig, ax = plt.subplots(figsize = (4,3.5),gridspec_kw = dict(top=0.8,bottom = 0.2,left = 0.2))#,height_ratios = 0.7)
    # plt.figure(figsize=(5,3.5))
    Ch2use = np.r_[1:6]
    Ch2use = np.r_[0:jData.nCh-1]
    for iCh in Ch2use:
        y2plot = jData.VtimeAvg[iCh,:]*1e3
        scale = np.min(y2plot)
        if sortBoolean:
            xx, yy = sort_two_lists(x2plot,y2plot)
        else:
            xx = x2plot; yy = y2plot
        if I_norm_Boolean:
            yy /=scale
        ll, = ax.plot(xx,yy)
        if calibrations != []:
            ll.set_label('%i nm; %.1f mV' % (calibrations.wavelengths[iCh]*1e9,-scale))
    plt.ylabel('Time-averaged Voltage (mV)')
    plt.xlabel('Scan position')

    return(ax)

if __name__ == "__main__":
    ee = experiment_settings(
                PMTBoolean_Left_Right_SecondRight=[False,True,False],
                        PulseGen = PulseGen_settings()
                        )

    date = '2021-12-13'; ee.optics_and_lighting.grating_gPerMM = 150; wwSource = [488e-9,532e-9,632e-9,694e-9,780e-9]
    aa = analysis_settings()
    sample = sampleInfo(DAC_name = 'FiberLight_%igPerMM' % (ee.optics_and_lighting.grating_gPerMM))
    ff = fileInfo(sample, file_number = 1, 
        folder = '../outputs/wavelengthCalibrations/',date=date)
    ss = all_settings(ee,aa,[],sample,ff,[])
    
    MotorPosition2calibrate = 600
    
    plot_spectrometer_calibration(ss,wwSource, MotorPosition2calibrate)