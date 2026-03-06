"""
Created on Friday, Sep 2022

a variation by Zack Geballe of the FLIR sofware. 

Functions used to stream the FLIR cameras. See also _FLIR4PMT.py.

# =============================================================================
# Copyright (c) 2001-2021 FLIR Systems, Inc. All Rights Reserved.
#
# This software is the confidential and proprietary information of FLIR
# Integrated Imaging Solutions, Inc. ("Confidential Information"). You
# shall not disclose such Confidential Information and shall use it only in
# accordance with the terms of the license agreement you entered into
# with FLIR Integrated Imaging Solutions, Inc. (FLIR).
#
# FLIR MAKES NO REPRESENTATIONS OR WARRANTIES ABOUT THE SUITABILITY OF THE
# SOFTWARE, EITHER EXPRESSED OR IMPLIED, INCLUDING, BUT NOT LIMITED TO, THE
# IMPLIED WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR
# PURPOSE, OR NON-INFRINGEMENT. FLIR SHALL NOT BE LIABLE FOR ANY DAMAGES
# SUFFERED BY LICENSEE AS A RESULT OF USING, MODIFYING OR DISTRIBUTING
# THIS SOFTWARE OR ITS DERIVATIVES.
# =============================================================================
#
# This AcquireAndDisplay.py shows how to get the image data, and then display images in a GUI.
# This example relies on information provided in the ImageChannelStatistics.py example.
#
# This example demonstrates how to display images represented as numpy arrays.
# Currently, this program is limited to single camera use.
# NOTE: keyboard and matplotlib must be installed on Python interpreter prior to running this example.
"""

import os
import PySpin
import matplotlib.pyplot as plt
import sys
import keyboard
import time
import numpy as np
import imageio

from measure._FLIR4PMT import set_gain, configure_exposure

def zoom_and_plot_image_popout_window(image_data, ROI_xy):
    xx = ROI_xy[0]
    yy = ROI_xy[1]
    # Draws an image on the current figure
#    plt.imshow(image_data[yy[0]:yy[1],xx[0]:xx[1],::-1], cmap='gray',extent=(xx[0],xx[1],yy[1],yy[0]))
   # plt.imshow(image_data[yy[0]:yy[1],xx[0]:xx[1],::-1], extent=(xx[0],xx[1],yy[1],yy[0]),origin='lower')
  #  plt.imshow(image_data[yy[0]:yy[1],xx[0]:xx[1]], origin = 'lower',extent = [*xx,*yy])
    plt.imshow(image_data[yy[1]:yy[0]:-1,xx[1]:xx[0]:-1], extent=[*xx,*yy], origin='lower')
    return()

def initialize_standard_popout_window():
    fig = plt.figure(1,figsize = (14,10))
    return(fig)

def plot_image_popout_window(image=[], ROI_xy = []):
### A HACK TO PLOT IMAGE IN POPOUT WINDOW
   # global continue_recording
    continue_recording = True

    # Figure(1) is default so you can omit this line. Figure(0) will create a new window every time program hits this line
    fig = initialize_standard_popout_window()

    # Retrieve and display images
    while(continue_recording):
        zoom_and_plot_image_popout_window(image,ROI_xy)
            
        # Interval in plt.pause(interval) determines how fast the images are displayed in a GUI
        # Interval is in seconds.
        plt.pause(0.1) #0.001
    
        # Clear current reference of a figure. This will improve display speed significantly
        plt.clf()
    
        # If user presses enter, close the program
        if keyboard.is_pressed('ENTER'):
           
           # Close figure
           plt.close('all')             
           continue_recording=False  


    return(True)

#global continue_recording
#continue_recording = True

# def handle_close(evt):
#     """
#     This function will close the GUI when close event happens.
#     :param evt: Event that occurs when the figure closes.
#     :type evt: Event
#     """
#     global continue_recording
#     continue_recording = False

def acquire_and_display_images(cc, nodemap_tldevice, print_comments, im2overlay=[]):
    """
    This function continuously acquires images from a device and display them in a GUI.

    :param cam: Camera to acquire images from.
    :param nodemap: Device nodemap.
    :param nodemap_tldevice: Transport layer device nodemap.
    :type cam: CameraPtr
    :type nodemap: INodeMap
    :type nodemap_tldevice: INodeMap
    :return: True if successful, False otherwise.
    :rtype: bool
    """

    cam = cc.cam
    nodemap = cc.nodemap

   # global continue_recording
    continue_recording = True
    sNodemap = cam.GetTLStreamNodeMap()

    # Change bufferhandling mode to NewestOnly
    node_bufferhandling_mode = PySpin.CEnumerationPtr(sNodemap.GetNode('StreamBufferHandlingMode'))
    if not PySpin.IsAvailable(node_bufferhandling_mode) or not PySpin.IsWritable(node_bufferhandling_mode):
        print('Unable to set stream buffer handling mode.. Aborting...')
        return False

    # Retrieve entry node from enumeration node
    node_newestonly = node_bufferhandling_mode.GetEntryByName('NewestOnly')
    if not PySpin.IsAvailable(node_newestonly) or not PySpin.IsReadable(node_newestonly):
        print('Unable to set stream buffer handling mode.. Aborting...')
        return False

    # Retrieve integer value from entry node
    node_newestonly_mode = node_newestonly.GetValue()

    # Set integer value from entry node as new value of enumeration node
    node_bufferhandling_mode.SetIntValue(node_newestonly_mode)

 #   print('*** IMAGE ACQUISITION ***\n')
    try:
        node_acquisition_mode = PySpin.CEnumerationPtr(nodemap.GetNode('AcquisitionMode'))
        if not PySpin.IsAvailable(node_acquisition_mode) or not PySpin.IsWritable(node_acquisition_mode):
            print('Unable to set acquisition mode to continuous (enum retrieval). Aborting...')
            return (False)

        # Retrieve entry node from enumeration node
        node_acquisition_mode_continuous = node_acquisition_mode.GetEntryByName('Continuous')
        if not PySpin.IsAvailable(node_acquisition_mode_continuous) or not PySpin.IsReadable(
                node_acquisition_mode_continuous):
            print('Unable to set acquisition mode to continuous (entry retrieval). Aborting...')
            return (False)

        # Retrieve integer value from entry node
        acquisition_mode_continuous = node_acquisition_mode_continuous.GetValue()

        # Set integer value from entry node as new value of enumeration node
        node_acquisition_mode.SetIntValue(acquisition_mode_continuous)

    #    print('Acquisition mode set to continuous...')

        #  Begin acquiring images
        #
        #  *** NOTES ***
        #  What happens when the camera begins acquiring images depends on the
        #  acquisition mode. Single frame captures only a single image, multi
        #  frame catures a set number of images, and continuous captures a
        #  continuous stream of images.
        #
        #  *** LATER ***
        #  Image acquisition must be ended when no more images are needed.
        cam.BeginAcquisition()

 #       print('Acquiring images...')

        #  Retrieve device serial number for filename
        #
        #  *** NOTES ***
        #  The device serial number is retrieved in order to keep cameras from
        #  overwriting one another. Grabbing image IDs could also accomplish
        #  this.
        device_serial_number = ''
        node_device_serial_number = PySpin.CStringPtr(nodemap_tldevice.GetNode('DeviceSerialNumber'))
        if PySpin.IsAvailable(node_device_serial_number) and PySpin.IsReadable(node_device_serial_number):
            device_serial_number = node_device_serial_number.GetValue()
            if print_comments:
                print('Device serial number retrieved as %s...' % device_serial_number)
                

        # Close program
        if print_comments:
            print('Press enter to stop streaming camera...')

        # Figure(1) is default so you can omit this line. Figure(0) will create a new window every time program hits this line
        fig = initialize_standard_popout_window()
        #fig, ax = plt.s
      #  ax = plt.axes(fig)
       # ax.invert_yaxis()

        # Close the GUI when close event happens
        #fig.canvas.mpl_connect('close_event', handle_close)

        # Retrieve and display images
        while(continue_recording):
            try:

                #  Retrieve next received image
                #
                #  *** NOTES ***
                #  Capturing an image houses images on the camera buffer. Trying
                #  to capture an image that does not exist will hang the camera.
                #
                #  *** LATER ***
                #  Once an image from the buffer is saved and/or no longer
                #  needed, the image must be released in order to keep the
                #  buffer from filling up.
                
                image_result = cam.GetNextImage(1000)
                

                #  Ensure image completion
                if image_result.IsIncomplete():
                    print('Image incomplete with image status %d ...' % image_result.GetImageStatus())

                else:                    
                    # Convert to color image
                    image_converted = image_result.Convert(PySpin.PixelFormat_BGR8)

                    # Getting the image data as a numpy array
                    image_data = image_converted.GetNDArray()
                    
                    #Option to add overlay
                    if im2overlay != []:
                        im_new = np.asarray(image_data)
                        bb = (im2overlay[:,:,::-1] + im_new)/2
                        bb = im2overlay[:,:,::-1] 
                        image_data = bb.astype(int)
                    
                    # if cc.streaming_zoom_level == 0: # No zoom
                    #     ss = np.shape(image_data)
                    #     ROI_xy = [[0,ss[1]],[0,ss[0]]]
                    # elif cc.streaming_zoom_level == 1:
                    #     ROI_xy = [[400,1000],[250,850]]
                    # elif cc.streaming_zoom_level == 2:
                    #     ROI_xy = [[550,850],[400,700]]
                    
                    image_data = np.flipud(image_data)
                    zoom_and_plot_image_popout_window(image_data,cc.ROI_xy)
                    
                    # Interval in plt.pause(interval) determines how fast the images are displayed in a GUI
                    # Interval is in seconds.
                    plt.pause(0.01) #Original 0.001 seconds
                
                    # Clear current reference of a figure. This will improve display speed significantly
                    plt.clf()
                
                    # If user presses enter, close the program
                    if keyboard.is_pressed('ENTER'):
                       if print_comments:
                           print('Program is closing...')
                       
                       # Close figure
                       plt.close('all')             
                #       input('Done! Press Enter to exit...')
                       continue_recording=False  
                   # plt.imshow(image_data[:,:,::-1], cmap='gray')
                    #plt.imshow(image_data, cmap='gray')

  
                                         

                #  Release image
                #
                #  *** NOTES ***
                #  Images retrieved directly from the camera (i.e. non-converted
                #  images) need to be released in order to keep from filling the
                #  buffer.
                image_result.Release()

            except PySpin.SpinnakerException as ex:
                print('Error: %s' % ex)
                return(False)

        #  End acquisition
        #
        #  *** NOTES ***
        #  Ending acquisition appropriately helps ensure that devices clean up
        #  properly and do not need to be power-cycled to maintain integrity.
        cam.EndAcquisition()

    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        return(False)

    return(True)


def run_single_camera(cc,print_comments,im2overlay = []):
    """
    This function acts as the body of the example; please see NodeMapInfo example
    for more in-depth comments on setting up cameras.

    :param cam: Camera to run on.
    :type cam: CameraPtr
    :return: True if successful, False otherwise.
    :rtype: bool
    """
    try:
        result = True

        nodemap_tldevice = cc.cam.GetTLDeviceNodeMap()

        # Initialize camera
        cc.cam.Init()

        # Retrieve GenICam nodemap
        cc.nodemap = cc.cam.GetNodeMap()
        
        # Set gain
        set_gain(cc.cam,cc.nodemap,cc.gain)
        # Set exposure time with hack to fix problem with streaming vs. snapshot
        configure_exposure(cc)
        
        # Acquire images
        result_new = acquire_and_display_images(cc, nodemap_tldevice,print_comments,im2overlay=im2overlay)
        result &= result_new
        # Deinitialize camera
        cc.cam.DeInit()

    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        result = False

    return(True)


def streamFLIR(ccc, iCamera = 1, print_comments = True,
               overlayFilePathBase='', overlayDeltaXY = [0,0]):
    """
    Example entry point; notice the volume of data that the logging event handler
    prints out on debug despite the fact that very little really happens in this
    example. Because of this, it may be better to have the logger set to lower
    level in order to provide a more concise, focused log.

    :return: True if successful, False otherwise.
    :rtype: bool
    """
    result = True
    
    # Retrieve singleton reference to system object
    system = PySpin.System.GetInstance()

    # Get current library version
    version = system.GetLibraryVersion()
    if print_comments:
        print('Library version: %d.%d.%d.%d' % (version.major, version.minor, version.type, version.build))

    # Retrieve list of cameras from the system
    cam_list_unordered = system.GetCameras()

    num_cameras = cam_list_unordered.GetSize()
    if print_comments:
        print('Number of cameras detected: %d' % num_cameras)

    # Finish if there are no cameras
    if num_cameras == 0:

        # Clear camera list before releasing system
        cam_list_unordered.Clear()

        # Release system instance
        system.ReleaseInstance()

        print('Not enough cameras!')
        input('Done! Press Enter to exit...')
        return False

##    Load overlay image
    fpb = overlayFilePathBase
    if fpb != '':
        if iCamera == 0:
            side='Left'
        else:
            side = 'Right'
        fp = '%s_whiteLightPhoto_Pinhole_%s_afh.jpg'%(fpb,'Right')
        print('loading', fp)
        if os.path.exists(fp):
            def shiftImage(a,dx,dy):
                # dx = int(dx/2)
                # dy = int(dy/2)
                b = np.zeros(np.shape(a))
                b = np.roll(a,dy,axis = 0)
                if dy > 0:
                    b[:dy,:,:] = 0
                else:
                    c = np.shape(b)[0]-dy
                    b[c:,:,:] = 0
                b = np.roll(b,dx,axis = 1)
                if dx > 0:
                    b[:,:dx,:] = 0
                else:
                    c = np.shape(b)[1]-dx
                    b[:,c:,:] = 0
                return(b)
            im = imageio.imread(fp)
            im2overlay = np.asarray(im)
            dx,dy = overlayDeltaXY
            im2overlay = shiftImage(im2overlay,dx,dy)
        else:
            raise Exception('File to overlay, %s, does not exist' %(fp))
    else:
   # if 1:
        im2overlay = []
        
    # Run example on each camera
    #iCamera = 0
    #while iCamera < 2:
    if 1:
        if print_comments:
            print('Running example for camera %d...' % iCamera)
        
        
        result_new = run_single_camera(ccc[iCamera],
                                    print_comments,im2overlay = im2overlay)
        result &= result_new 

    # Release reference to camera
    # NOTE: Unlike the C++ examples, we cannot rely on pointer objects being automatically
    # cleaned up when going out of scope.
    # The usage of del is preferred to assigning the variable to None.
    for cc in cam_list_unordered:
        del cc

    # Clear camera list before releasing system
    cam_list_unordered.Clear()

    print('Releasing...')
    # Release system instance
    system.ReleaseInstance()
    print('Released.')

    return result


if __name__ == "__main__":
    from _FLIR4PMT import FLIR_user_settings, setup_and_order_all_FLIRs, close_FLIR
    from IPython import get_ipython
    c2use = FLIR_user_settings(trigger_type='Software', gain = 10)
    cc_settings = [c2use, c2use, c2use, c2use]
    FLIR_settings, FLIR_system = setup_and_order_all_FLIRs(cc_settings)
    get_ipython().run_line_magic('matplotlib', 'qt')
    streamFLIR(FLIR_settings, iCamera=0, print_comments = False)
    get_ipython().run_line_magic('matplotlib', 'inline')
    close_FLIR(FLIR_settings, FLIR_system)
