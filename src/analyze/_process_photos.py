"""
Created on Mon Nov  1 16:38:25 2021

@author: Zack Geballe

The main processing code for analyzing photos from the FLIR CMOS cameras

"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy.interpolate import interp1d
import imageio
import copy
from matplotlib.patches import Circle
from scipy.ndimage import interpolation
from cycler import cycler
from scipy.optimize import leastsq, curve_fit
from scipy.ndimage import gaussian_filter, uniform_filter

from ._process_functions_general import gsFig, date_summation, JouleHeatingProcessingOptions, load_metadata
from ._process_Picoscope_functions import  PicoScopeFileOptions
from ._process_PMT_functions import OneParamPlanckFunction, TwoParamPlanckFunction, Planck,  PMTempFile

import pdb

def FLIR_filter(im, gain):
    n2downsample = 1
    if gain >= 40:
        n2downsample = 10
    elif gain >= 30:
        n2downsample = 3
    if n2downsample > 1:
       # print('Downsampling by %ix%i pixels before finding iMax' %(n2downsample,n2downsample))
        im = uniform_filter(im, size=n2downsample, mode='constant')
        #im = gaussian_filter(im_above_bknd, sigma=n2downsample)
    return(im)

def FLIR_max_temperature(image,gain,nHeatingReps,durationHot):
   # print('max',np.max(image))
    if np.max(image) > 0.99:
        row,col,iColor = np.unravel_index(np.argmax(image, axis=None), np.shape(image))
        plt.gcf().set_facecolor('red')
        return('\n Saturation of %s pixel (%i, %i). > %i percent.' % (['red', 'green','blue'][iColor], col, row, 99))
    else:
        
        #intensity = np.average(image,axis=2)
        intensity = np.array(image)[:,:,1] #green 
        intensity = FLIR_filter(intensity,gain)
        row,col = np.unravel_index(np.argmax(intensity, axis=None), intensity.shape)
        max_intensity = intensity[row,col]
        iNorm = max_intensity   /10**(gain/20)/nHeatingReps
        iNorm_per_emission = 1e-8 *durationHot #counts/ (W/sr/m^2/nm)
        ## WORK TO DO: harmonize this routine with T_OneColor in _process_PMT_functions.py
        T4interp = np.r_[1000:7000:100] #K
        V4interp = []
        emissivity = 0.5
        for T in T4interp:
            I_greybody = TwoParamPlanckFunction(532e-9,emissivity,T) #W/sr/m^2/nm
            V4interp.append(I_greybody) #V
        f_I2T = interp1d(V4interp, T4interp, fill_value='extrapolate')
        T = f_I2T(iNorm/iNorm_per_emission) 
        T = np.round(T/100)*100
       # plt.plot(col,row,'+')
        s2return = '\n max T ~ %i K (%.1f percent on green at pixel %i, %i. Assumes hot for %i us.)'%(T, max_intensity*100, col, row, durationHot*1e6)
        return(s2return)


 # ######## Glow detection functions ######

def processingOptions_for_glow_detection(OneDataSet):
    metadata = load_metadata(OneDataSet.fileI)
    pOpts= JouleHeatingProcessingOptions(
        photo = photo_options(
            OneDataSet.fileI,
            plot_Direct_Boolean= True,
            plot_Pinhole_Boolean= False,
            attempt_glow_detection_Boolean  = True,
            lineout_Boolean = False,
            overlay_afh_Boolean=False, 
            #brighten_factor = 10,
            xlimits = [1,1360], 
            ylimits = [1,1024],
            n_stdev_above_mean_for_glow=metadata.n_stdev_above_mean_for_glow
            )
        )
    return(pOpts)


# def convert_settings_to_fileI(settings):
#     return(fileInfo(settings.file.sample, folder = settings.file.folder, date = settings.file.date, file_number = settings.file_number)

def glow_detection_by_settings(settings):
    OneDataSet = PicoScopeFileOptions(fileI = settings.file,
                                      LeftPMT = PMTempFile(),
                                      RightPMT = PMTempFile(),
                                      )
    return(glow_detection(OneDataSet))

def glow_detection(OneDataSet):
    pOpts = processingOptions_for_glow_detection(OneDataSet)
    allFigs = {}
    allFigs["FLIR"] = initialize_FLIR_gsFigs(pOpts.photo)
    print('Searching for glow in %s' %(OneDataSet.fileI.fnameRaw))
    Boolean_to_return= plot_FLIR(OneDataSet,pOpts,allFigs["FLIR"])
    # Boolean_to_return = False
    # if OneDataSet.fileI.file_number > 20:
    #     Boolean_to_return = True
    plt.show()
    return(Boolean_to_return)

def test_list_for_glow_detection(datasets):
    detection_booleans = []
    for dd in datasets:
        detection_booleans.append(glow_detection(dd))
    return(detection_booleans)

############

def choose_photo_views(pOpts):
    if not(pOpts.photo.summer2022_Boolean) and not(pOpts.photo.preJune2022_Boolean):
        iViews = []; view_names = []
        if pOpts.photo.plot_Direct_Boolean:
            iViews.append(0)
            view_names.append('Direct')
        if pOpts.photo.plot_Pinhole_Boolean:
            iViews.append(1)
            view_names.append('Pinhole')
        #iViews = [0,1]
        #view_names = ['Direct','Pinhole']
    else:
        if pOpts.photo.summer2022_Boolean:
            iViews = [0,1]
            view_names = ['Far','Pinhole']
            # view_names = ['Near','Pinhole']
        else:
            iViews = [1]
            view_names = ['Pinhole']      
    return(iViews,view_names)

def adjust_image(im, pOpts, view= 'Pinhole', afh_Boolean = False):
    #Adjust brightness and contrast of image, and perhaps flip up-down
    #Unpack
    if afh_Boolean:
        str2add = 'overlay_'
    else:
        str2add = ''
    brighten_factor = float(getattr(pOpts.photo, '%sbrighten_factor' % str2add))
    contrast_factor = getattr(pOpts.photo, '%scontrast_factor' % str2add)
    im = im/255.0
    im_adjusted = copy.copy(im)
    #Brighten and change contrast 
    im_adjusted  = im_adjusted *brighten_factor
    im_adjusted  = (im_adjusted -0.5)*contrast_factor + 0.5
    # Clip to avoid warning from scipy/optimizie/minpack.py line 828
    im_adjusted  = np.clip(im_adjusted ,a_min = 0, a_max = 1)
    # Flip all images left-right
    im = np.fliplr(im)      
    im_adjusted = np.fliplr(im_adjusted)
    # Flip non-pinhole images up-down
    if not(view == 'Pinhole') or pOpts.photo.summer2022_Boolean:
        im = np.flipud(im)
        im_adjusted = np.flipud(im_adjusted)
    # if not(pOpts.photo.summer2022_Boolean) and view == 'Pinhole':
    #     im = np.flipud(im)
    #     im_adjusted = np.flipud(im_adjusted)
    return(im,im_adjusted)

def adjust_image_from_run_settings(im,settings, light_source = 'heat',view = 'Pinhole'):
    if light_source == 'heat':
        pOpts =  JouleHeatingProcessingOptions(photo = photo_options(settings.file, 
                                 brighten_factor = settings.experiment.photos.brighten_factor_heat,
                                 contrast_factor = 1,
                                 overlay_afh_Boolean = False))        
    elif light_source == 'whiteLight':
        pOpts =  JouleHeatingProcessingOptions(photo = photo_options(settings.file, 
                                 brighten_factor = 1,
                                 contrast_factor = 1,
                                 overlay_afh_Boolean = False))
    im, im_adjusted = adjust_image(im, pOpts, view = view, afh_Boolean = False)
    return(im, im_adjusted)


def choose_photo_filename(fileI, pOpts, view, side):
    if pOpts.photo.afh_version2use != []:
        version2add = '.%s' % pOpts.photo.afh_version2use
    else:
        version2add = ''
        # Choose file name
    fname_heat = '%s_heatPhoto_%s_%s.jpg' %(fileI.fnameRaw,view,side)
    fname_afh = '%s%s_whiteLightPhoto_%s_%s_afh.jpg' %(fileI.fnameRaw,version2add,view,side)
    if pOpts.photo.preJune2022_Boolean: # Old file names
        fname_heat = '%s_heatPhoto_%s.jpg' %(fileI.fnameRaw,side)
        fname_afh = '%s_afh_%sPhoto_%s.jpg' %(fileI.fnameRaw,'pinhole',side)
    return(fname_heat,fname_afh)

def useAxes(gsFig2use):
    plt.figure(gsFig2use.figN)
    return(gsFig2use,0)

def plot_lineout(im, pOpts, photo_processed, FLIR_gsFigs, photos):

    def average4lineout(xy,width_length,angle):
        if photos.side == 'Right':
            angle = 180-angle
        ww,ll = np.array(width_length)/pOpts.photo.mPerPixel
        x1 = int(xy[0]-ll)
        x2 = int(xy[0]+ll)
        y1 = int(xy[1]-ll)
        y2 = int(xy[1]+ll)
    
        I2rot = im[y1:y2,x1:x2,:]
        I_rot = interpolation.rotate(I2rot, angle, axes=(1, 0), reshape=True, output=None, 
            order=3, mode='constant', cval=0.0, prefilter=True)    
        if 0:
            plt.figure()
            plt.imshow(I_rot)
            plt.xlim(0,3*ll)
            plt.ylim(0,3*ll)
        ss = np.shape(I_rot)
        xy2 = [ss[1]/2,ss[0]/2]
        y1 = int(xy2[1]-ww/2)
        y2 = int(xy2[1]+ww/2)
        x1 = int(xy2[0]-ll/2)
        x2 = int(xy2[0]+ll/2)
        I2avg = I_rot[y1:y2,x1:x2,:]
    
        Iavg = np.mean(I2avg,axis=0)
        distance = (np.r_[0:int(x2-x1)]-(x2-x1)/2)*pOpts.photo.mPerPixel
        label4x = 'x ($\mu$m)'
    
        if 1: # Plot rotated rectangle
            dx1 = ll/2*np.cos(angle*np.pi/180)
            dx2 = -ww/2*np.sin(angle*np.pi/180)
            dy1 = ll/2*np.sin(angle*np.pi/180)
            dy2 = ww/2*np.cos(angle*np.pi/180)
            xs = [xy[0]+dx1+dx2,xy[0]+dx1-dx2,xy[0]-dx1-dx2,xy[0]-dx1+dx2,xy[0]+dx1+dx2]
            ys = [xy[1]+dy1+dy2,xy[1]+dy1-dy2,xy[1]-dy1-dy2,xy[1]-dy1+dy2,xy[1]+dy1+dy2]
            plt.plot(xs,ys,'w-',lw=1)
            
        return(distance,Iavg)
    
    xy = pOpts.photo.pinhole_xy_matrix[photos.iView][photos.iSide]
    ## Save center and pixel size
    photo_processed.pinhole_pixel_xy = xy
    photo_processed.mPerPixel = pOpts.photo.mPerPixel

    if photos.view in ['Far','Near']:
        view_name = 'Direct'
    else:
        view_name = photos.view

    if pOpts.photo.lineout_across_Boolean:
        directions = ['acrossI','alongI']
    else:
        directions = ['alongI']
    for i_dir,lineout_direction in enumerate(directions):
        gsFig2use, iAx0 = useAxes(FLIR_gsFigs[view_name])
        plt.figure(gsFig2use.figN) 
        plt.gcf().sca(gsFig2use.axes[iAx0+photos.iSide])
        if lineout_direction =='acrossI': # x_FWHM
            wl = pOpts.photo.lineout_across_width_length
            aa = pOpts.photo.lineout_angle + 90 
        else:
            wl = pOpts.photo.lineout_width_length
            aa = pOpts.photo.lineout_angle 
        distance,Iavg = average4lineout(xy,wl,aa)
        # print(len(distance)); print(len(Iavg)); pdb.set_trace()

        gsFig2use, iAx0 = useAxes(FLIR_gsFigs["lineout_"+view_name])
        plt.figure(gsFig2use.figN) 
        plt.gcf().sca(gsFig2use.axes[iAx0+photos.iSide+2*i_dir])
        #colorCycle = ['g','b','r']
        colorCycle = ['r','g','b']; centralWavelengths = [640e-9, 540e-9, 450e-9]
        # gsFig2use.axes[iAx0+photos.iSide].set_prop_cycle(cycler('color', colorCycle))
        for i in np.r_[0:len(colorCycle)]:
            plt.plot(distance*1e6, Iavg[:,i],color=colorCycle[i])
        plt.xlabel('Distance ($\mu$m)')
        plt.ylabel('Avg. counts')

        if not(pOpts.photo.use_afh_for_lineout_Boolean):
            if pOpts.photo.color4FWHM in colorCycle:
                iColor = colorCycle.index(pOpts.photo.color4FWHM)
                # Find dark current from a corner square with size = 50 x 50
                n = 50
                Idark = np.mean(im[0:n,0:n,iColor])
                # Find noise in dark current from a corner rectangle with size = 50 x lineout_width (pixels)
                dn = int(pOpts.photo.lineout_width_length[0]/pOpts.photo.mPerPixel) # n pixels width
                noiseOfLineout = np.mean(np.std(np.mean(im[0:n,0:dn,iColor],axis=1)))
                
                oneColorLineout(distance,Iavg[:,iColor],centralWavelengths[iColor],
                    Idark, noiseOfLineout, pOpts, photo_processed, 
                    photos.fname_heat,lineout_direction=lineout_direction)
                # print(lineout_direction)
                # pdb.set_trace()
            else:
                raise Exception('pOpts.photo.color4FWHM is not in colorCycle')
        # pdb.set_trace()
    return()

def search_for_glow(photos,fileI,pOpts):
   print('Searching %.1f stdev above mean' %pOpts.photo.n_stdev_above_mean_for_glow)
   im = photos.im_heat
   nPixels_to_filter = 10 #NOTE: 2.7 um per pixel / 20x = 0.135 micron of sample/pixel

   im_above_bknd = (im-np.mean(im))
#   im_filtered = uniform_filter(im_above_bknd, size=nPixels_to_filter, mode='constant')
   im_filtered = gaussian_filter(im_above_bknd, sigma=nPixels_to_filter)
   max_filtered_image = np.max(im_filtered)
   thr_1 = pOpts.photo.percent_full_scale_for_glow
   thr_2  = pOpts.photo.n_stdev_above_mean_for_glow*np.std(im_above_bknd)
   threshold = np.min((thr_1,thr_2))
   if max_filtered_image > threshold:
       BB = True 
   else:
       BB = False
   plt.gca().imshow(im_filtered/ max_filtered_image)
   plt.gca().set_title('%s \n %s %s \n %i pixel 2d filter \n Glow Boolean = %s' % (fileI.fnameRaw, photos.view, photos.side, nPixels_to_filter, BB))
   ###### For debugging #########
   # fig = plt.figure()
   # ax1 = fig.add_subplot(121)  # left side
   # ax2 = fig.add_subplot(122)  # right side
   # ax1.imshow(im_above_bknd)
   # ax2.imshow(im_filtered)
   print('For %s side...' % photos.side)
   print('max_filtered_image: %.3f' % max_filtered_image)
   print('threshold 1 = %.1f' % (thr_1))
   print('threshold 2 (%.1f x sigma) = %.3f' % (pOpts.photo.n_stdev_above_mean_for_glow, thr_2))
   print('Glow boolean = %s' % BB)
   # plt.show()
   # quit()
   ###########
   return(BB)

def plot_FLIR(dataset, pOpts, FLIR_gsFigs):
    fileI = dataset.fileI
    dataset.photo = all_photo_results()
    def plot_circle():
        r = pOpts.photo.circle_diameter/pOpts.photo.mPerPixel/2
        print('r',r)
        circ = Circle((xy[0],xy[1]),radius=r,edgecolor='w',fc='none',lw=1)
        gsFig2use.axes[iAx0+iSide].add_patch(circ)
        return()
    def plot_scalebar():  
        ylimits = gsFig2use.axes[iAx0+iSide].get_ylim()
        xlimits = gsFig2use.axes[iAx0+iSide].get_xlim()
        if pOpts.photo.scale_bar_location == 'lower_right':
            x_ratio = 0.22; y_ratio = 0.82
            verticalalignment = 'center_baseline'
        elif pOpts.photo.scale_bar_location == 'upper_right':
            x_ratio = 0.22; y_ratio = 0.18
            verticalalignment = 'bottom'
        else:
            raise Exception('scale_bar_location must be lower_right or upper_right')
        x0 = xlimits[0]*x_ratio+xlimits[1]*(1-x_ratio)
        y0 = ylimits[0]*y_ratio+ylimits[1]*(1-y_ratio)
        nn = pOpts.photo.scale_bar/pOpts.photo.mPerPixel
        color = 'w'
        if pOpts.photo.scale_bar_orientation == 'horizontal':
            xx = [x0-nn/2,x0+nn/2]; yy = [y0,y0]
        elif pOpts.photo.scale_bar_orientation == 'vertical':
            xx = [x0, x0]; yy = [y0 - nn/2, y0 + nn/2]
        plt.plot(xx,yy,color,lw=pOpts.photo.scale_bar_linewidth)
        fontsize = (pOpts.photo.scale_bar_linewidth/2)**0.5 * 14
        if pOpts.photo.scale_bar_label_Boolean:
            plt.text(x0,y0,'\n %i $\mu$m' % (pOpts.photo.scale_bar*1e6),color=color,\
                 horizontalalignment='center',
                 verticalalignment=verticalalignment,
                 fontsize=fontsize)
        return()
    
    class load_oneSide_oneView:
        def __init__(self, 
                    view = 'Pinhole',
                    side = 'Left',
                    pOpts = [],
                    ):
            fname_heat, fname_afh = choose_photo_filename(fileI, pOpts, view, side)
            self.view = view
            self.side = side
            self.iView = iView
            self.iSide = iSide
            self.fname_heat = fname_heat
            self.fname_afh = fname_afh
            # Load and adjust brightness and contrast of files
            if pOpts.photo.heat_Boolean:
                self.im_heat = imageio.imread(fileI.folder+fname_heat)
                self.im_heat, self.im_heat_adjusted = adjust_image(self.im_heat,pOpts,view)
            if pOpts.photo.overlay_afh_Boolean:
                try:
                    self.im_afh = imageio.imread(fileI.folder+fname_afh)
                    self.im_afh, self.im_afh_adjusted = adjust_image(self.im_afh,pOpts,view,afh_Boolean=True)
                except:
                    msg = '%s not found' % fname_afh
                    if pOpts.photo.sequenceOfPDFsBoolean:
                        print('WARNING:', msg)
                    else:
                        raise Exception(msg)

    iSides = []
    BB = np.array(pOpts.photo.photo_Booleans_matrix)
    for ii in [0,1]:
        if any(BB[:,ii]):
            iSides.append(ii)
    iViews, view_names = choose_photo_views(pOpts)
    glow_detection_Boolean = False
    for iView,view in zip(iViews,view_names):
        for iSide in iSides:
            if iSide == 0:
                side = 'Left'
            else:
                side = 'Right'
            if pOpts.photo.photo_Booleans_matrix[iView][iSide]:
                oneSide_oneView = load_oneSide_oneView(view,side,pOpts)
                ## PLOT
                gsFig2use, iAx0 = useAxes(FLIR_gsFigs[view])
                plt.figure(gsFig2use.figN) 
                plt.gcf().sca(gsFig2use.axes[iAx0+iSide])
                if pOpts.photo.heat_Boolean:
                    plt.imshow(oneSide_oneView.im_heat_adjusted)
                if pOpts.photo.overlay_afh_Boolean and hasattr(oneSide_oneView,'im_afh'):
                    plt.imshow(oneSide_oneView.im_afh_adjusted,  alpha=pOpts.photo.overlay_alpha, interpolation='bilinear')#,cmap=plt.cm.viridis)
                if pOpts.photo.xy_range_around_pinhole == None: 
                    xx = pOpts.photo.xlimits
                    yy = pOpts.photo.ylimits
                else:#interpret as relative to pinhole center
                    xy = pOpts.photo.pinhole_xy_matrix[iView][iSide]
                    dxy = pOpts.photo.xy_range_around_pinhole
                    xx = xy[0]+np.r_[-1,1]*dxy[0]
                    yy = xy[1]+np.r_[-1,1]*dxy[1]
                plt.xlim(xx)
                plt.ylim(yy)
                # ANNOTATE
                aa = pOpts.photo.lineout_angle
                if pOpts.photo.circle_diameter != []:
                    plot_circle()
                if pOpts.photo.scale_bar != []:
                    plot_scalebar()
              #  B1 = (view == 'Far' or not(pOpts.photo.summer2022_Boolean))
                B2 = pOpts.photo.lineout_Booleans_DirectPinhole[iView]
                if B2: # DEBUGGING NEEDED

                    if pOpts.photo.use_afh_for_lineout_Boolean:
                        im = oneSide_oneView.im_afh
                    else:
                        im = oneSide_oneView.im_heat
                    # pdb.set_trace()
                    setattr(dataset.photo,side+view,photo_results(dataset,iView))
                    plot_lineout(im, pOpts, getattr(dataset.photo,side+view), FLIR_gsFigs, oneSide_oneView)

                ## Option to attempt glow detection
                if pOpts.photo.attempt_glow_detection_Boolean:
                    Boolean_new = search_for_glow(oneSide_oneView,fileI,pOpts) 
                    glow_detection_Boolean = (glow_detection_Boolean or Boolean_new)
    # pdb.set_trace()
    return(glow_detection_Boolean)

class photo_options:
    def __init__(self, fileI, 
                process_all_Boolean = False,
                sequenceOfPDFsBoolean = False,
                plot_Direct_Boolean = True,
                plot_Pinhole_Boolean = True,
                attempt_glow_detection_Boolean =False,
                lineout_Booleans_DirectPinhole = [], #To be advanced to default = [True,True]
                lineout_OneColorT_Boolean = True,
              #  misalignment_plot_limits_xy  = [[0,10e-6],[0,4000]],
                 lineout_Boolean = True, #To be deprecated
                 lineout_Direct_Photo_Boolean = False, #To be deprecated
                 use_afh_for_lineout_Boolean = False,
                 pinhole_xy_matrix =[[[720,540],[720,540]], # xy Left, Right Direct
                                          [[720,540],[720,540]]], # xy Left, Right Pinhole
                 lineout_angle = 70, lineout_width_length = [5e-6,100e-6],
                 lineout_across_Boolean  = False,
                 lineout_across_width_length = None,
                 T_center = [],
                 PMT_based_T_center  = True,
                 xlimits =  None, 
                 ylimits = None,   
                 xy_range_around_pinhole = None,
                 magnification = 20,
                 scale_bar = [], 
                 scale_bar_location = 'lower_right',
                 scale_bar_orientation = 'horizontal',
                 scale_bar_linewidth  = 2,
                 scale_bar_label_Boolean = True,
                 heat_Boolean = True,
		    	 overlay_afh_Boolean = False,
                 afh_version2use = [],
                 overlay_alpha = 0.5, 
                 circle_diameter = [], 
                 brighten_factor = 1,
                 contrast_factor = 1,
                 overlay_brighten_factor = 1, 
                 overlay_contrast_factor = 1,
                 color4FWHM = 'g',
                 distance0_guess_for_fitting = 0e-6,
                 n_stdev_above_mean_for_glow = 0.5,
                 percent_full_scale_for_glow = 0.05, #fraction of 255 counts
                 gridlines_Boolean = False,
                 photo_Booleans_matrix = [[1,1],
                                          [1,1]]
                 ):
        self.process_all_Boolean = process_all_Boolean
        self.fnameRaw4photo = fileI.fnameRaw
        self.sequenceOfPDFsBoolean = sequenceOfPDFsBoolean
        self.preJune2022_Boolean = False
        self.summer2022_Boolean = False
        date_summed = date_summation(fileI.fnameRaw)
        if date_summed < 2022 + 6/12:
            self.preJune2022_Boolean = True
        else:
            if date_summed < 2022 + 8.5/12:
                self.summer2022_Boolean = True
        self.plot_Direct_Boolean = plot_Direct_Boolean
        self.plot_Pinhole_Boolean = plot_Pinhole_Boolean
        self.attempt_glow_detection_Boolean = attempt_glow_detection_Boolean 
        if lineout_Booleans_DirectPinhole == []:
            self.lineout_Booleans_DirectPinhole  = [lineout_Direct_Photo_Boolean,lineout_Boolean]
        else:
            self.lineout_Booleans_DirectPinhole = lineout_Booleans_DirectPinhole  
        self.lineout_OneColorT_Boolean = lineout_OneColorT_Boolean
    #    self.misalignment_plot_limits_xy = misalignment_plot_limits_xy
        self.use_afh_for_lineout_Boolean = use_afh_for_lineout_Boolean
        self.pinhole_xy_matrix = pinhole_xy_matrix
        self.lineout_angle = lineout_angle
        self.lineout_width_length = lineout_width_length
        self.lineout_across_Boolean = lineout_across_Boolean 
        if lineout_across_width_length == None:
            lineout_across_width_length = [lineout_width_length[0],lineout_width_length[1]/2]
        self.lineout_across_width_length = lineout_across_width_length
        self.T_center = T_center
        self.PMT_based_T_center = PMT_based_T_center
        self.xlimits = xlimits
        self.ylimits = ylimits
        self.xy_range_around_pinhole = xy_range_around_pinhole
        if not(xlimits == None and ylimits == None) and not(xy_range_around_pinhole == None):
            raise Exception('Please set xlimits = None and ylimits = None, or xy_range_around_pinhole = None, beacuse these attributes conflict.') 
        self.magnification = magnification
        if self.preJune2022_Boolean:
            extraMag = 200/150
        else:
            extraMag = 1
#        self.mPerPixel = 4.89e-6/magnification/extraMag  NOT sure why I thought 4.89 um/pixel in ~June 2022!!
        self.mPerPixel = 3.45e-6/magnification/extraMag
        self.scale_bar = scale_bar
        self.scale_bar_location = scale_bar_location
        self.scale_bar_orientation = scale_bar_orientation 
        self.scale_bar_linewidth = scale_bar_linewidth 
        self.scale_bar_label_Boolean = scale_bar_label_Boolean 
        self.heat_Boolean = heat_Boolean
        self.overlay_afh_Boolean = overlay_afh_Boolean
        self.afh_version2use = afh_version2use
        self.overlay_alpha = overlay_alpha
        self.circle_diameter = circle_diameter
        self.brighten_factor = brighten_factor
        self.contrast_factor = contrast_factor
        self.overlay_brighten_factor = overlay_brighten_factor
        self.overlay_contrast_factor = overlay_contrast_factor
        self.color4FWHM = color4FWHM
        self.distance0_guess_for_fitting = distance0_guess_for_fitting #m, for FWHM fitting
        self.n_stdev_above_mean_for_glow = n_stdev_above_mean_for_glow
        self.percent_full_scale_for_glow = percent_full_scale_for_glow
        self.gridlines_Boolean  = gridlines_Boolean
        self.photo_Booleans_matrix = photo_Booleans_matrix

class all_photo_results:
    def __init__(self,folder='',fname=''):
        self.fname = fname

class photo_results:
    def __init__(self,dataset,iView):#, side = '',
                 #gaussian_x0_sigma_yscale = []):
        if hasattr(dataset.metadata,'max_exposureTimeHeat'):
            CGM = dataset.metadata.cameraGainMatrix
            ET = dataset.metadata.max_exposureTimeHeat
            self.gain=CGM[1][iView]
            self.exposure_time  = ET
        else:
            self.gain = []
            self.exposure_time = ET                     

def gaussian(x,x0,sigma,y0,yscale):
    y = y0+yscale*np.exp(-(x-x0)**2/(2*sigma**2))
    return(y)

def greybody_gaussian(wv_Tmax_Idark_x ,x0, sigma, yscale):
    wavelength = wv_Tmax_Idark_x[0]
    Tmax = wv_Tmax_Idark_x[1]
    Idark = wv_Tmax_Idark_x[2]
    x = wv_Tmax_Idark_x[3:]
    T = gaussian(x,x0,sigma,0,Tmax-300)+300
    bb = Planck(wavelength,T)
    I = yscale*bb/np.max(bb) + Idark
    return(I)


def oneColorLineout(x2fit, y2fit, wv_central, Idark, noiseOfLineout, 
    pOpts, photo_processed, fileName, lineout_direction = 'alongI'):
    ax1 = plt.gca()
    ax2 = ax1.twinx()
    quantNoise = 1/255
    noise_ratio_for_plot = 3


    def fit_lineout_convolve_gaussian():
        x0_guess = pOpts.photo.distance0_guess_for_fitting
        yscale_guess = 100
        sigma_guess = 15e-6 #m
        ######  Step 1: Fit lineout intensity to gaussian convolved with blackbody. 
        ######          Peak is at blackbody(T_center)*effective_emissivity. 
        ######          Assume constant dark current. ##########    
        p_guess = [x0_guess,sigma_guess,yscale_guess]
        wv_Tmax_Idark_x = np.r_[wv_central, pOpts.photo.T_center, Idark, x2fit]
        if 0: ## Option to plot guess
            I_guess = greybody_gaussian(wv_Tmax_Idark_x ,*p_guess)
            plt.plot(x2fit*1e6,I_guess,'k--')
        p_fit, pcov = curve_fit(greybody_gaussian,  wv_Tmax_Idark_x, y2fit, p0=p_guess, maxfev=5000)
        I_dark_fit = p_fit[1]
        p_guess2 = [np.mean(x2fit),np.std(x2fit),0,np.max(y2fit)]
        p_fit2,pcov2 = curve_fit(gaussian, x2fit, y2fit, p0=p_guess2)
        print('Greybody gaussian fit:',p_fit)
        print('Gaussian fit:',p_fit2)
        setattr(photo_processed,'Greybody_Gaussian_fit_x0_sigma_yscale_%s' % lineout_direction, list(p_fit)) # Save for processed file
        setattr(photo_processed,'Gaussian_fit_x0_sigma_yscale_%s' % lineout_direction, list(p_fit2)) # Save for processed file
        return()

    if 0:# OLD WAY, from Geballe et al., 2021 Pt paper
        fit_lineout_convolve_gaussian()
        plt.axes(ax1)
        FWHM = 2.35*p_fit[1] 
        FWHM_2 = 2.35*p_fit2[1]
        
        I_fit = greybody_gaussian(wv_Tmax_Idark_x , *p_fit)
        I_fit2 = gaussian(x2fit,*p_fit2)
        c1 = [0.5, 0.5, 0.5]
        plt.plot(x2fit*1e6, I_fit, '-', color = c1)
        plt.plot(x2fit*1e6, Idark*np.ones(np.shape(x2fit)),'--',color=c1)
        plt.title('%s \n I FWHM = %.2f $\mu$m \n Temp FWHM = %.1f $\mu$m \n dark current = %.2f' % (fileName[:-4], FWHM_2*1e6,FWHM*1e6, Idark),fontsize = '11')
        ################ 
        plt.axes(ax2)
        Idark2use = I_dark_fit  
        if pOpts.photo.lineout_OneColorT_Boolean:
            ###### Step 2: Peak Scaling
            # Find where I drops too close to background
            # i4Tplot = np.argwhere(I_fit>Idark+noiseOfLineout*noise_ratio_for_plot)
            i4Tplot = [i for i, If in enumerate(I_fit) if If > Idark2use + noiseOfLineout*noise_ratio_for_plot ]
            x2fit_res = x2fit[i4Tplot]*1e6
            y2fit_res = y2fit[i4Tplot]
            effective_emissivity = p_fit[2]/Planck(wv_central,pOpts.photo.T_center) #Counts/unit of radiance??
            for jj, linestyle in zip([-1,1,0],['--','--','-']):
                y3 = y2fit_res+(noiseOfLineout+quantNoise)*jj
                T_one_color = []
                for yy in y3:
                    p_fit = curve_fit(OneParamPlanckFunction,
                        [effective_emissivity,wv_central],
                        yy,
                        p0 = pOpts.photo.T_center)
                    T2add = p_fit[0][0]
                    T_one_color.append(T2add)
                T_one_color = np.array(T_one_color)
    else: # peak scaling from Rainey and Kavner, 2014
        Idark2use = Idark
        if pOpts.photo.lineout_OneColorT_Boolean:
            i4Tplot = [i for i, y in enumerate(y2fit) if y > Idark2use + noiseOfLineout*noise_ratio_for_plot ]
            x2fit_res = x2fit[i4Tplot]*1e6
            y2fit_res = y2fit[i4Tplot]
            for jj, linestyle in zip([-1,1,0],['--','--','-']):
                y3 = y2fit_res+(noiseOfLineout+quantNoise)*jj
                y4 = y3 - Idark2use
                # plt.plot(x2fit,y3*pOpts.photo.T_center/np.max(y3),'b')
                h = 6.62e-34; c = 2.99e8; kB = 1.380649e-23
                XX1 = np.exp(h*c/(wv_central*kB*pOpts.photo.T_center))-1 # exp(hc/lambda kB T_peak) - 1
                XX2 = XX1 * np.max(y4)/y4 + 1 #  PS2 = PS1 * I_peak/I_xy + 1 = exp(hc/lambda kB T_xy) 
                T_one_color = h*c/(wv_central*kB*np.log(XX2)) # hc/lambda kB log(PS2) = T_xy 
        fit_lineout_convolve_gaussian()

    if pOpts.photo.lineout_OneColorT_Boolean:
        plt.plot(x2fit_res,T_one_color,'m'+linestyle)
        locs_x1 = ax1.get_xticks()
        ax2.set_ylabel('Temperature (K)', rotation = -90,labelpad=15)
        setattr(photo_processed,'OneColor_distance_%s' % lineout_direction, list(x2fit_res*1e-6))#[i4Tplot])
        setattr(photo_processed,'OneColor_temperature_%s' % lineout_direction, list(T_one_color))
    setattr(photo_processed,'Lineout_intensity_%s' % lineout_direction, list(y2fit_res-Idark2use))
    setattr(photo_processed,'Lineout_distance_%s' % lineout_direction, list(x2fit_res*1e-6))

    return()
        
def initialize_FLIR_gsFigs(FLIR_Opts):
    d = {}
    plt.rcParams.update({'font.size': 14})
         
    # d["Near"] = gsFig(figN = 30, figsize=(10,6), nrows=1, ncols=2, 
    #     wspace=0.5,hspace = 0.4,\
    #         left=0.2,bottom = 0.2,top = 0.9, right = 0.8)  
        
    if FLIR_Opts.summer2022_Boolean:
        view = 'Far'
        # view = 'Near'
    else:
        view = 'Direct'

    if FLIR_Opts.plot_Direct_Boolean and any(FLIR_Opts.photo_Booleans_matrix[0]):
        d[view] = gsFig(figN = 31, figsize=(7,4), nrows=1, ncols=2, 
                            wspace=0.5,hspace = 0.4,\
                                left=0.15,bottom = 0.05,top = 0.95, right = 0.95) 

    if FLIR_Opts.plot_Pinhole_Boolean and any(FLIR_Opts.photo_Booleans_matrix[1]):
        d["Pinhole"] = gsFig(figN = 32, figsize=(7,3), nrows=1, ncols=2, 
                            wspace=0.5,hspace = 0.4,\
                                left=0.15,bottom = 0.05,top = 0.95, right = 0.95) 
        
    if FLIR_Opts.lineout_Booleans_DirectPinhole[0]:
            if 1:#FLIR_Opts.lineout_Direct_Photo_Boolean and any(FLIR_Opts.photo_Booleans_matrix[0]):
                d["lineout_Direct"] = gsFig(figN = 33, figsize=(10, 8), nrows=2, ncols=2, 
                            wspace=0.7,hspace = 0.7,\
                            left=0.1,bottom = 0.1,top = 0.9, right = 0.9,
                            gridlines_Boolean = FLIR_Opts.gridlines_Boolean) 

    if FLIR_Opts.lineout_Booleans_DirectPinhole[1]:
            if 1:# any(FLIR_Opts.photo_Booleans_matrix[1]):
                d["lineout_Pinhole"] = gsFig(figN = 34, figsize=(10, 8), nrows=2, ncols=2, 
                            wspace=0.7,hspace = 0.7,\
                            left=0.1,bottom = 0.1,top = 0.9, right = 0.9,
                            gridlines_Boolean = FLIR_Opts.gridlines_Boolean) 
    return(d)


def saveFLIRFigs(processingOptions,folder,FLIR_axes,fileI,sequenceBoolean=False):
    base_name = fileI.fnameSequence
    aa = FLIR_axes
    for name in aa:
        plt.figure(aa[name].figN)
        fEndings = ['.pdf']
        if sequenceBoolean:#processingOptions.PMT.sequenceOfPDFsBoolean:
            fEndings = ['.jpg']
            base_name = fileI.fname_up_to
#            base_name = '%s-up-to-%3f' % (base_name, fileI.)
        else:
            fEndings = ['.pdf']
            base_name = fileI.fnameSequence
        base2 = base_name+'FLIR'+name
        for fEnding in fEndings:
            name2save = base2+fEnding
            plt.savefig(folder+name2save, dpi = 200, bbox_inches = "tight",transparent = False)
            print('Saved',name2save)
    return

if __name__ == "__main__":
    print('Work in progress.')
