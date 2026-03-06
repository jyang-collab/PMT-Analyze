"""
Created on Mon Nov  1 16:16:35 2021

@author: Zack Geballe

A code to analyze intensity on the PMT (i.e. PMT voltage)

""" 

import numpy as np
import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont, PSDraw
import matplotlib.patches as patches
import copy
from scipy.interpolate import interp1d

#from _process_Sequence_preJune2022 import process_Seq, find_ii4Experiment, list_dataSets, set_colors4plot
from ._process_Sequence import process_Seq, find_ii4Experiment, list_datasets, set_colors4plot
from ._process_PMT_functions import *


def set_colors4plot_wavelengths(dataSet):
    if len(dataSet) > 0:
        from matplotlib import cm
        from cycler import cycler
        nColors = len(dataSet)
        Zcolors = cm.rainbow(np.linspace(1*len(dataSet)/7, 0, nColors))
        plt.rc('axes', prop_cycle=(cycler(color=Zcolors)))
    else:
        raise Exception('No data files, so no colors created for plots.')
    return()

def plot_PMT_Intensity(ax, ii, x2plot, fileI, dataSet, dataSet4norm, calibrations):

    dataSet.folder = fileI.folder
    dataSet.fname = '%s_%sPMT.json'%(fileI.fnameRaw, dataSet.side)
    print('Processing file %s with W lamp file %s ...' %
          (dataSet.fname, calibrations.WlampFileOpts.fname))
    jData = loadPicoScopeDataJSON(dataSet.folder,dataSet.fname)
    jData4norm = loadPicoScopeDataJSON(calibrations.WlampFileOpts.folder, calibrations.WlampFileOpts.fname)

    Iavg = np.mean(jData.VrepAvg,axis=1) #V
    Iavg4norm = np.mean(jData4norm.VrepAvg,axis=1)
    Inorm = Iavg/Iavg4norm
    for iCh in dataSet.Ch2use:
        ll, = ax.plot(x2plot,Inorm[iCh],'.')#,label='%i nm' % (calibrations.wavelengths[iCh]*1e9))
        if ii == 0 :
            ll.set_label('%i nm; %.1f mV' % (calibrations.wavelengths[iCh]*1e9,-Iavg4norm[iCh]*1e3))
    return(Inorm)

def isolate_each_color(imArray):
    imEachColor = []
    for ii in [0,1,2]:
        imEachColor.append(copy.copy(imArray))
        for jj in [0,1,2]:
            if (ii != jj):
                imEachColor[ii][:,:,jj] = 0
    return(imEachColor)
    
def plot_lineouts(imArray, imageOpts, showAllColors = False):
    
    center = imageOpts.mirrorPinholeCoords
    dx ,dy = imageOpts.lineout_dxdy
    direction = imageOpts.lineout_direction
    
    anchorPt = np.array([int(center[0]),int(center[1])])-np.array([dx,dy])
    imEachColor = isolate_each_color(imArray)
    xx = np.r_[int(center[0])-dx:int(center[0])+dx]
    yy = np.r_[int(center[1])-dy:int(center[1])+dy]
    if imageOpts.plotImagesBoolean:
        for ii in np.r_[-1:3]:
            if not(showAllColors) and (ii == -1):
    #            fig = plt.figure(3,figsize = (10,5))
                plt.subplots(1,2,figsize = (6,3))
                ax1 = plt.subplot(1,2,1)
            if showAllColors:
                fig, ax1 = plt.subplots()
            if showAllColors or ii == -1:
                rect = patches.Rectangle(anchorPt, 2*dx, 2*dy, linewidth=1,
                             edgecolor='w', facecolor="none")
                ax1.add_patch(rect)
            if ii != -1:
                if showAllColors: #OPTION TO SHOW ALL COLORS
                    plt.imshow(imEachColor[ii])
            else:
                plt.imshow(imArray)
    if imageOpts.plotImagesBoolean:
        if showAllColors:
            plt.figure()
            plt.subplots(1)
            ax2 = plt.axes()
        else:
            ax2 = plt.subplot(1,2,2)

    colors = ['r','g','b']
    for ii in np.r_[0:3]:
        im = imEachColor[ii]
        if direction == 'horizontal':
            ll = xx
            l0 = center[0]
            zz = np.mean(im[yy][:,xx][:,:,ii],axis = 0)
        else:
            ll = yy
            l0 = center[1]
            zz = np.mean(im[yy][:,xx][:,:,ii],axis = 1)
        z1 = np.max(zz)
        z0 = np.min(zz)
        zzNorm = (zz-z0)/(z1-z0)
        if imageOpts.plotImagesBoolean:
            plt.plot(ll,zzNorm,'-',color=colors[ii])
        #Find edges
        lll = []
        for ratio in [0.1,0.9]:
            iiCloseBy = np.where(np.abs(zzNorm-ratio)<0.05)[0]
            ll0 = []
            for jj in [0,-1]:
                ii0 = iiCloseBy[jj]
                if 1: #Option to interpolate for sub-pixel precision
                    x2search = 10
                    if ii0 < x2search:
                        print('Warning: algorithm found %.1f level at left edge of image' %ratio)
                        ii0 = x2search
                    if ii0 > len(zzNorm)-x2search:
                        print('Warning: algorithm found %.1f level at right edge of image' %ratio)
                        ii0 = len(zzNorm)-x2search                
                    pixelResoultion = 10
                    n4Dense = pixelResoultion*x2search*2
                    ii2interp = np.r_[ii0-x2search:ii0+x2search]
                    zzNorm2interp = zzNorm[ii0-x2search:ii0+x2search]
                    f1 = interp1d(ii2interp,zzNorm2interp)
                    iiDense = np.linspace(ii2interp[0],ii2interp[-1],n4Dense)
                    ll0.append(ll[ii0]-x2search+np.argmin(np.abs(f1(iiDense)-ratio))*len(ii2interp)/len(iiDense))
                else:
                    ll0.append(ll[ii0])
            lll.append(ll0)  
            if imageOpts.plotImagesBoolean:
                plt.plot(ll0,[ratio,ratio],'x',color=colors[ii])
        if ii == 0:
            imageOpts.centerOfLight = np.mean(lll[-1])
            print('Center position (pix):',imageOpts.centerOfLight)
            if imageOpts.plotImagesBoolean:
                plt.plot(imageOpts.centerOfLight,ratio,'*',color = colors[ii])
    if imageOpts.plotImagesBoolean:
        ylim = ax2.get_ylim()
        plt.plot([l0,l0],ylim,'k--')
        plt.xlabel('%s pixel' %direction)    
        plt.ylabel('I norm')
        # Add twin axis
        #    imageOpts.pixPerUm_indirect
        #    plt.xlabel('Distance ($\mu$m)')
    return()
    
def findSamplePinhole(fileI,side,imageOpts,photoTypeInName = 'heatPhoto'):
    fname = '%s_%s_%s.jpg' % (fileI.fnameRaw, photoTypeInName , side)
    with Image.open(fileI.folder+fname) as im:
        plot_lineouts(np.asarray(im),imageOpts)
        plt.suptitle(fname)
    return()
    
def sort_two_lists(list1,list2):
    zipped_lists = zip(list1, list2)
    sorted_pairs = sorted(zipped_lists, key=lambda x: x[0])
    tuples = zip(*sorted_pairs)
    list1, list2 = [list(tuple) for tuple in  tuples]
    return(list1,list2)

def process_Seq_I(dataSets,calibrationsBothSides,processingOptions,plot_sample_location = True):
    dataSet4norm  = dataSets[0]
    if dataSet4norm.LeftPMTBoolean and not(dataSet4norm.RightPMTBoolean):
        calibrations = calibrationsBothSides.L
        calibrations.WlampFileOpts = dataSet4norm.LeftPMT
        side = 'Left'
    elif dataSet4norm.RightPMTBoolean:
        calibrations = calibrationsBothSides.R
        calibrations.WlampFileOpts = dataSet4norm.RightPMT
        side = 'Right'
    else:
        raise Exception('Choose a side by setting LeftPMTBoolean=True, or RightPMTBoolean=True.')
    set_colors4plot_wavelengths(calibrations.WlampFileOpts.Ch2use)
    x2plot = []
    ii = 0
    for OneDataSet in dataSets:
        if processingOptions.image.findSamplePinholeBoolean:
            findSamplePinhole(OneDataSet.fileI, side, processingOptions.image)
            x2plot.append(processingOptions.image.centerOfLight)
            xlabel = 'Center of light (pixel)'
        else:
            x2plot.append(ii)
            xlabel = 'File no'
        ii += 1
        
    
    fig, ax = plt.subplots(figsize = (8,5))
    
    IInorm = []
    for xx,OneDataSet in zip(x2plot,dataSets):
        if dataSet4norm.LeftPMTBoolean:
            dataSet =  OneDataSet.LeftPMT
        else:
            dataSet = OneDataSet.RightPMT
        IInorm.append(plot_PMT_Intensity(ax, ii, xx, OneDataSet.fileI, dataSet, dataSet4norm, calibrations))

    IInorm = np.array(IInorm)
    x2plot, IInorm = sort_two_lists(x2plot,IInorm)
    IInorm = np.array(IInorm)
    for iCh in dataSet.Ch2use:
        plt.plot(x2plot,IInorm[:,iCh])
    
    tt = 'Intensity normalized by %s_%sPMT' % (dataSet4norm.fileI.fnameRaw, calibrations.WlampFileOpts.side)
    plt.xlabel(xlabel)
    plt.ylabel('I norm.')
    if plot_sample_location:
        decorate_I_plot(processingOptions,ax,xlabel,plot_title=tt)
    else:
        plt.plot([0,1],[10**-0.5, 10**-0.5],'k--')
    return()

def decorate_I_plot(processingOptions,ax,xlabel,plot_title = ''):
    aa = processingOptions.image.xlim4ChromAbb 
    if aa == []:
        xlim = np.array(ax.get_xlim())
    else:
        xlim = np.array(aa)
    for yy in [0,1]:
        plt.plot(xlim,[yy,yy],'k--')
    plt.xlim(xlim)

    plt.legend()
    ax2 = ax.twiny()
    im = processingOptions.image 
    if im.lineout_direction == 'horizontal':
        l0 = im.mirrorPinholeCoords[0]
    else:
        l0 = im.mirrorPinholeCoords[1]
    xLimTwin = (xlim-l0)/im.pixPerUm_indirect   
    aa = im.mirrorPinholeDiameter
    plt.plot([np.mean(xLimTwin)-aa/2,np.mean(xLimTwin)+aa/2],[0.5, 0.5],'k-',lw =3)
    plt.text(np.mean(xLimTwin),0.5,'mirror pinhole',verticalAlignment='bottom',horizontalAlignment='center')
    plt.xlim(xLimTwin)
    plt.xlabel('Pinhole-pinhole distance')
    plt.title(plot_title)
    return()