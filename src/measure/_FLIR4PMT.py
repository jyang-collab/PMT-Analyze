"""
Created on Friday, Sep 2022

a variation by Zack Geballe of the FLIR sofware. 

Functions used for the FLIR cameras. See also _FLIRstream4PMT.py. 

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

"""

import numpy as np
import os
import sys
import matplotlib.pyplot as plt
import time
from operator import attrgetter
import copy

import pyvisa
import PySpin

from measure._close_setup import close_setup

def open_FLIR(print_comments = False):
    # Retrieve singleton reference to system object
    system = PySpin.System.GetInstance()

    # Get current library version
    version = system.GetLibraryVersion()
  #  print('Library version: %d.%d.%d.%d' % (version.major, version.minor, version.type, version.build))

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

        print('No cameras!')
        return False
    
    return(cam_list_unordered,system)

def set_gain(cam,nodemap, gain):
    # Retrieve node (Enumeration node in this case)
    node_gainauto_mode = PySpin.CEnumerationPtr(nodemap.GetNode("GainAuto"))

    # EnumEntry node (always associated with an Enumeration node)
    node_gainauto_mode_off = node_gainauto_mode.GetEntryByName("Off")

    # Turn off Auto Gain
    node_gainauto_mode.SetIntValue(node_gainauto_mode_off.GetValue())
    
    # Retrieve node (float)
    node_iGain_float = PySpin.CFloatPtr(nodemap.GetNode("Gain"))
    # Set gain to 0.6 dB
    node_iGain_float.SetValue(gain)

    return()

def configure_exposure(cc, print_comments = False):
    cam = cc.cam
    exposure_time=cc.exposure_time
    trigger_type = cc.trigger_type

    if trigger_type == 'Hardware':
       #s print('Exposure will be set by pulse from hardware')
        return True
    else:
        """
         This function configures a custom exposure time. Automatic exposure is turned
         off in order to allow for the customization, and then the custom setting is
         applied.
    
         :param cam: Camera to configure exposure for.
         :type cam: CameraPtr
         :return: True if successful, False otherwise.
         :rtype: bool
        """
        if print_comments:
            print('*** CONFIGURING EXPOSURE ***')
    
        try:
            result = True
    
            # Turn off automatic exposure mode
            #
            # *** NOTES ***
            # Automatic exposure prevents the manual configuration of exposure
            # times and needs to be turned off for this example. Enumerations
            # representing entry nodes have been added to QuickSpin. This allows
            # for the much easier setting of enumeration nodes to new values.
            #
            # The naming convention of QuickSpin enums is the name of the
            # enumeration node followed by an underscore and the symbolic of
            # the entry node. Selecting "Off" on the "ExposureAuto" node is
            # thus named "ExposureAuto_Off".
            #
            # *** LATER ***
            # Exposure time can be set automatically or manually as needed. This
            # example turns automatic exposure off to set it manually and back
            # on to return the camera to its default state.
    
            if cam.ExposureAuto.GetAccessMode() != PySpin.RW:
                print('Unable to disable automatic exposure. Aborting...')
                return False
    
            cam.ExposureAuto.SetValue(PySpin.ExposureAuto_Off)
          #  print('Automatic exposure disabled...')
    
            if cam.ExposureMode.GetAccessMode() != PySpin.RW:
                print('Unable to set Exposure Mode. Aborting...')
                return False
    
            # Set exposure time manually; exposure time recorded in microseconds
            #
            # *** NOTES ***
            # Notice that the node is checked for availability and writability
            # prior to the setting of the node. In QuickSpin, availability and
            # writability are ensured by checking the access mode.
            #
            # Further, it is ensured that the desired exposure time does not exceed
            # the maximum. Exposure time is counted in microseconds - this can be
            # found out either by retrieving the unit with the GetUnit() method or
            # by checking SpinView.
    
            if cam.ExposureTime.GetAccessMode() != PySpin.RW:
                print('Unable to set exposure time. Aborting...')
                return False
    
            # Ensure desired exposure time does not exceed the maximum
            exposure_time_to_set = exposure_time*1e6
            exposure_time_to_set = min(cam.ExposureTime.GetMax(), exposure_time_to_set)
            cam.ExposureTime.SetValue(exposure_time_to_set)
            if print_comments:
                t2print = exposure_time_to_set/1e6
                print('Shutter time set to %s s' % t2print)
    
        except PySpin.SpinnakerException as ex:
            print('Error: %s' % ex)
            result = False

    return result

def reset_exposure(cam):
    """
    This function returns the camera to a normal state by re-enabling automatic exposure.

    :param cam: Camera to reset exposure on.
    :type cam: CameraPtr
    :return: True if successful, False otherwise.
    :rtype: bool
    """
    try:
        result = True

        # Turn automatic exposure back on
        #
        # *** NOTES ***
        # Automatic exposure is turned on in order to return the camera to its
        # default state.

        if cam.ExposureAuto.GetAccessMode() != PySpin.RW:
            print('Unable to enable automatic exposure (node retrieval). Non-fatal error...')
            return False

        cam.ExposureAuto.SetValue(PySpin.ExposureAuto_Continuous)

     #   print('Automatic exposure enabled...')

    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        result = False

    return result


def configure_trigger(cc, print_comments=False):
    cam = cc.cam
    trigger_type = cc.trigger_type
    """
    This function configures the camera to use either
    - no trigger, meaning the software grabs an image
    - analog hardware trigger with trigger width determining exposure time

     :param cam: Camera to configure trigger for.
     :type cam: CameraPtr
     :return: True if successful, False otherwise.
     :rtype: bool
    """
    if print_comments:
        print('*** CONFIGURING TRIGGER ***')

#    print('Note that if the application / user software triggers faster than frame time, the trigger may be dropped / skipped by the camera.\n')
#   print('If several frames are needed per trigger, a more reliable alternative for such case, is to use the multi-frame mode.\n\n')

    if trigger_type == 'None':
        if print_comments:
            print('No trigger (i.e. code triggers via USB)')
    elif trigger_type == 'Hardware':
        if print_comments:
            print('Analog hardware trigger')
    else: 
        print('ERROR: trigger_type must be \'Hardware\' or \'None\' ')
        return Falses
    try:
        result = True

        if cam.ExposureMode() != PySpin.ExposureMode_TriggerWidth:
            # Ensure trigger mode off
            # The trigger must be disabled in order to configure whether the source
            # is software or hardware.
            if cam.TriggerMode.GetAccessMode() != PySpin.RW :
                print('Unable to disable trigger mode and ExposureMode is not TriggerWidth. Aborting...')
                return False

            cam.TriggerMode.SetValue(PySpin.TriggerMode_Off)
           # print('Trigger mode disabled...')
        
        # Set TriggerSelector to FrameStart
        # For this example, the trigger selector should be set to frame start.
        # This is the default for most cameras.
        if cam.TriggerSelector.GetAccessMode() != PySpin.RW:
            print('Unable to get trigger selector (node retrieval). Aborting...')
            return False
        cam.TriggerSource.SetValue(PySpin.TriggerSelector_FrameStart)

        #print('Trigger selector set to frame start...')
        
        # Select trigger source
        # The trigger source must be set to hardware or software while trigger
		# mode is off.
        if cam.TriggerSource.GetAccessMode() != PySpin.RW:
            print('Unable to get trigger source (node retrieval). Aborting...')
            return False

        if trigger_type == 'None':
            cam.ExposureMode.SetValue(PySpin.ExposureMode_Timed)
            cam.TriggerMode.SetValue(PySpin.TriggerMode_Off)
      #      print('ExposureMode = Timed; TriggerMode = Off')
        elif trigger_type == 'Hardware':
            cam.TriggerSource.SetValue(PySpin.TriggerSource_Line0)
            cam.ExposureMode.SetValue(PySpin.ExposureMode_TriggerWidth)
        #    print('Trigger source set to hardware...')

    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        return False
    return result

def getSerialNumber(nodemap_tldevice,print_comments = False):
    device_serial_number = ''
    node_device_serial_number = PySpin.CStringPtr(nodemap_tldevice.GetNode('DeviceSerialNumber'))
    if PySpin.IsAvailable(node_device_serial_number) and PySpin.IsReadable(node_device_serial_number):
        device_serial_number = node_device_serial_number.GetValue()
        if print_comments: 
            print('Device serial number retrieved as %s...' % device_serial_number)
    return(device_serial_number)

def acquireOneImage(cam, nodemap, nodemap_tldevice, timeout = 1, trigger_type = 'None',print_comments = False):
    filenames = []
    try:
        result = True
        #print('Acquisition mode set to continuous...')

       # print('Acquiring images...')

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
      #      print('Device serial number retrieved as %s...' % device_serial_number)

        # Retrieve, convert, and save images
        try:
            #  Retrieve the next image from the trigger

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
         #   print('timeout=', timeout,'seconds')
            timeout_ms = int(timeout*1000)
            image_result = cam.GetNextImage(timeout_ms)

            #  Ensure image completion
            #
            #  *** NOTES ***
            #  Images can easily be checked for completion. This should be
            #  done whenever a complete image is expected or required.
            #  Further, check image status for a little more insight into
            #  why an image is incomplete.
            if image_result.IsIncomplete():
                print('Image incomplete with image status %d ...' % image_result.GetImageStatus())
            else:
                #  Print image information; height and width recorded in pixels
                #
                #  *** NOTES ***
                #  Images have quite a bit of available metadata including
                #  things such as CRC, image status, and offset values, to
                #  name a few.
                width = image_result.GetWidth()
                height = image_result.GetHeight()
     #           print('Grabbed Image %d, width = %d, height = %d' % (i, width, height))

                #  Convert image to mono 8
                #
                #  *** NOTES ***
                #  Images can be converted between pixel formats by using
                #  the appropriate enumeration value. Unlike the original
                #  image, the converted one does not need to be released as
                #  it does not affect the camera buffer.
                #
                #  When converting images, color processing algorithm is an
                #  optional parameter.
#                    image_converted = image_result.Convert(PySpin.PixelFormat_Mono8, PySpin.HQ_LINEAR)

                image_converted = image_result.Convert(PySpin.PixelFormat_BGR8)

#                    PySpin.PixelFormat_JPEGColor8
                #PySpin.PixelFormat_RGB10
                #PySpin.PixelFormatInfoSelector_BayerGR8
               # PySpin.PixelFormatInfoSelector_RGB10
     #           image_converted = image_result.Convert(PySpin.PixelFormatInfoSelector_RGB16)
                


                #  Release image
                #
                #  *** NOTES ***
                #  Images retrieved directly from the camera (i.e. non-converted
                #  images) need to be released in order to keep from filling the
                #  buffer.
                image_result.Release()
              #  Convert the Image object to RGB array
                width = image_result.GetWidth()
                height = image_result.GetHeight()
                rgb_array = image_converted.GetData()
                rgb_array = rgb_array.reshape(height, width, 3)


        except PySpin.SpinnakerException as ex:
            cam.EndAcquisition()
            print('Error: %s' % ex)
            return(False,filenames)

        #  End acquisition
        #
        #  *** NOTES ***
        #  Ending acquisition appropriately helps ensure that devices clean up
        #  properly and do not need to be power-cycled to maintain integrity.
        cam.EndAcquisition()
    
    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        return(False,filenames)
    return(result, image_converted, rgb_array)


def start_FLIR(ccc, system):
    # Run example on each camera
    for i in range(len(ccc)):
       # print('i',i, 'in _FLIR4PMT.py')
        cc = ccc[i]
        """
        This function acts as the body of the example; please see NodeMapInfo example
        for more in-depth comments on setting up cameras.
    
        :param cam: Camera to run on.
        :type cam: CameraPtr
        :return: True if successful, False otherwise.
        :rtype: bool
        """
        # Initialize camera
        cc.cam.Init()
        # Retrieve GenICam nodemap
        cc.nodemap = cc.cam.GetNodeMap()
    
        # Set gain
        set_gain(cc.cam,cc.nodemap,cc.gain)
        # Configure trigger
        configure_trigger(cc)
        # Set exposure time
        configure_exposure(cc)
        
        # Set White Balance, WORK IN PROGRESS BY ZACK 
    #    ptrBalanceWhiteAuto = cc.nodemap.GetNode("BalanceWhiteAuto")
        
        
        # Set pixel format
#        cc.cam.PixelFormat.SetValue(PySpin.PixelFormat_BGR8)
        #  Begin acquiring images
        #
        #  *** NOTES ***
        #  What happens when the camera begins acquiring images depends on the
        #  acquisition mode. Single frame captures only a single image, multi
        #  frame catures a set number of images, and continuous captures a
        #  continuous stream of images. Because the example calls for the
        #  retrieval of 10 images, continuous mode has been set.
        #
        #  *** LATER ***
        #  Image acquisition must be ended when no more images are needed.
        cc.cam.BeginAcquisition()

    return()


def finish_FLIR(ccc, system, outputFolder,print_comments = False):
    filenames =[]
    # Run example on each camera
    for i in range(len(ccc)):
        cc = ccc[i]
        if print_comments:
            print('Collecting camera %d...' % i)
        result, image_converted, rgb_array = acquireOneImage(cc.cam, cc.nodemap, cc.nodemap_tldevice,
                    cc.timeout, cc.trigger_type)
        
        # Create a unique filename
        if i==1 or i == 3:
            nn2 = 'Right'
        else:
            nn2 = 'Left'


        ## PLOT, SAVE, CLOSE image.
        plt.figure()
        im2plot = rgb_array[:,:,::-1]        
        plt.imshow(im2plot)

        filenames.append(cc.filename) 

        #  Save image
        #
        #  *** NOTES ***
        #  The standard practice of the examples is to use device
        #  serial numbers to keep images of one device from
        #  overwriting those of another.
        
        if image_converted == []:
           raise Exception('Error: image_converted == []')

        image_converted.Save(outputFolder+filenames[-1])
        print('Saved', filenames[-1])
        plt.close() # Will replot with annotations
        # Reset exposure
        result &= reset_exposure(cc.cam)
    
    for cc in ccc: # Deinitialize camera
        cc.cam.DeInit()

        # Release reference to camera
        # NOTE: Unlike the C++ examples, we cannot rely on pointer objects being automatically
        # cleaned up when going out of scope.
        # The usage of del is preferred to assigning the variable to None.
        del cc.cam


    close_FLIR(ccc,system)
    return(filenames)

def close_FLIR(ccc,system):
    # Clear camera list before releasing system
    ccc[0].cam_list_unordered.Clear()

    t2sleep = 0.1#; print('Sleeping in close_FLIR for',t2sleep, 's')
    time.sleep(t2sleep)
    # Release system instance
    try:
        system.ReleaseInstance()
    except:
        try: #Second attempt to ReleaseInstance by opening and closing cameras.
            cam_list_unordered, FLIR_system = open_FLIR()
            cam_list_unordered.Clear()
            time.sleep(0.1)
            FLIR_system.ReleaseInstance()
        except:
            close_setup()
            raise Exception('FLIR/Spinnaker error - see above. Resetting mirrors, lights, inline plot. Quitting.')
    return()


def setup_single_camera(cam, nodemap, nodemap_tldevice, n2grab):
    """
    This function acquires and saves 10 images from a device.

    :param cam: Camera to acquire images from.
    :param nodemap: Device nodemap.
    :param nodemap_tldevice: Transport layer device nodemap.
    :type cam: CameraPtr
    :type nodemap: INodeMap
    :type nodemap_tldevice: INodeMap
    :return: True if successful, False otherwise.
    :rtype: bool
    """

    filenames = []
#    print('*** IMAGE ACQUISITION ***\n')
    try:
        result = True

        # Set acquisition mode to continuous
        #
        #  *** NOTES ***
        #  Because the example acquires and saves 10 images, setting acquisition
        #  mode to continuous lets the example finish. If set to single frame
        #  or multiframe (at a lower number of images), the example would just
        #  hang. This would happen because the example has been written to
        #  acquire 10 images while the camera would have been programmed to
        #  retrieve less than that.
        #
        #  Setting the value of an enumeration node is slightly more complicated
        #  than other node types. Two nodes must be retrieved: first, the
        #  enumeration node is retrieved from the nodemap; and second, the entry
        #  node is retrieved from the enumeration node. The integer value of the
        #  entry node is then set as the new value of the enumeration node.
        #
        #  Notice that both the enumeration and the entry nodes are checked for
        #  availability and readability/writability. Enumeration nodes are
        #  generally readable and writable whereas their entry nodes are only
        #  ever readable.
        #
        #  Retrieve enumeration node from nodemap

        # In order to access the node entries, they have to be casted to a pointer type (CEnumerationPtr here)
        node_acquisition_mode = PySpin.CEnumerationPtr(nodemap.GetNode('AcquisitionMode'))
        if not PySpin.IsAvailable(node_acquisition_mode) or not PySpin.IsWritable(node_acquisition_mode):
            print('Unable to set acquisition mode to continuous (enum retrieval). Aborting...')
            return False

        # Retrieve entry node from enumeration node
        node_acquisition_mode_continuous = node_acquisition_mode.GetEntryByName('Continuous')
        if not PySpin.IsAvailable(node_acquisition_mode_continuous) or not PySpin.IsReadable(node_acquisition_mode_continuous):
            print('Unable to set acquisition mode to continuous (entry retrieval). Aborting...')
            return False

        # Retrieve integer value from entry node
        acquisition_mode_continuous = node_acquisition_mode_continuous.GetValue()

        # Set integer value from entry node as new value of enumeration node
        node_acquisition_mode.SetIntValue(acquisition_mode_continuous)
        
    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        return False
    
    return(result)

def print_device_info(nodemap):
    """
    This function prints the device information of the camera from the transport
    layer; please see NodeMapInfo example for more in-depth comments on printing
    device information from the nodemap.

    :param nodemap: Transport layer device nodemap.
    :type nodemap: INodeMap
    :returns: True if successful, False otherwise.
    :rtype: bool
    """

    print('*** DEVICE INFORMATION ***\n')

    try:
        result = True
        node_device_information = PySpin.CCategoryPtr(nodemap.GetNode('DeviceInformation'))

        if PySpin.IsAvailable(node_device_information) and PySpin.IsReadable(node_device_information):
            features = node_device_information.GetFeatures()
            for feature in features:
                node_feature = PySpin.CValuePtr(feature)
                print('%s: %s' % (node_feature.GetName(),
                                  node_feature.ToString() if PySpin.IsReadable(node_feature) else 'Node not readable'))

        else:
            print('Device control information not available.')

    except PySpin.SpinnakerException as ex:
        print('Error: %s' % ex)
        return False

    return(result)

def find_cam_number(view='',side='', SN = []):
    if SN == []:
        if view == 'Pinhole':
            n = 1
        else:
            n = 3
        if side == 'Right':
            n += 1
    else:
        if SN == 21426799:
           n = 1
        elif SN == 21426801:
           n = 2
        elif SN == 22207580:
           n = 3
        elif SN == 22207581:
            n = 4
        else:
            raise Excpetion('Camera serial number not recognized')
    return(n)



class FLIR_user_settings:
    def __init__(self, exposure_time = 0.01, gain = 0, timeout = 3, 
                 trigger_type = 'Hardware', view = 'Pinhole',side = 'Left',
                 lightSource='whiteLight',chronology = 'afh',fnameRaw = '',
                 streaming_zoom_level = 0, plot_FLIR_with_titles = 1,
                 ):
        self.cam_number = find_cam_number(view=view,side=side)
        self.exposure_time = exposure_time
        self.gain = gain
        self.timeout = timeout #seconds
        self.trigger_type = trigger_type
        self.view = view
        self.side = side
        self.lightSource = lightSource
        self.chronology = chronology
        self.streaming_zoom_level = streaming_zoom_level
        self.plot_FLIR_with_titles = plot_FLIR_with_titles
        if streaming_zoom_level == 0: # No zoom
            self.ROI_xy = [[0,1440],[0,1080]]
        elif streaming_zoom_level == 1:
            self.ROI_xy = [[420,1020],[240,840]]
        elif streaming_zoom_level == 2:
            self.ROI_xy = [[570,870],[390,690]]
     #   self.brighten_factor = brighten_factor
        if chronology == '':
            sChron = ''
        else:
            sChron = '_'+chronology
        fn = '%s_%sPhoto_%s_%s%s.jpg' % (fnameRaw, lightSource, view, side, sChron)
        self.filename = fn
        
        if self.timeout <= self.exposure_time:
            raise Exception('Timeout must be longer than exposure_time')
#        print('light = ', lightSource, 'view =',view,'gain = ',gain)
        
class setup_one_FLIR:
    def __init__(self, cam,nodemap = []):
        self.cam = cam
    #    self.c_settings = c_settings
        #Retrieve TL device nodemap and print device information
        self.nodemap_tldevice = cam.GetTLDeviceNodeMap()
        #result &= print_device_info(nodemap_tldevice)
        self.nodemap = nodemap
        SN = int(getSerialNumber(self.nodemap_tldevice))
        self.serial_number = SN
        self.cam_number = find_cam_number(SN = SN)
            
   
def merge_two_class_instances(ob1, ob2):
    """
    an object's __dict__ contains all its 
    attributes, methods, docstrings, etc.
    """
    ob1.__dict__.update(ob2.__dict__)
    return ob1
    
def setup_and_order_all_FLIRs(user_settings,print_comments = False):
    # Open camera system and find all cameras
    cam_list_unordered, FLIR_system = open_FLIR()
    found_cameras = []
    for cam in cam_list_unordered:
        found_cameras.append(setup_one_FLIR(cam))
    # Filter and sort found cameras to match user_settings
    computer_generated_settings = []
    for uu in user_settings:
        for ff in found_cameras:
            if uu.cam_number == ff.cam_number:
                computer_generated_settings.append(ff)
    # Merge two classes and add attributes: cam_list_unordered
    all_FLIR_settings = []
    for settings1, settings2 in zip(user_settings,computer_generated_settings):
        aa = merge_two_class_instances(settings1,settings2)
        aa.cam_list_unordered = cam_list_unordered
        all_FLIR_settings.append(aa)    
    return(all_FLIR_settings, FLIR_system)

    
if __name__ == "__main__":
    c2use = camera_settings(trigger_type='None',exposure_time = 0.1,gain = 10)
    cc_settings = [c2use, c2use, c2use, c2use] 
    FLIR_sequence(cc_settings,'test',outputFolder='../outputs/')
    plt.show()
