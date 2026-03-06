# -*- coding: utf-8 -*-
"""
Created on Mon Nov  1 16:16:35 2021
@author: Zack Geballe
"""

import sys
sys.path.append('src')
from analyze import *
from calibrations import *

def load_PMT_calibrations(dataset):
    calibrations = PMT_calibrations(
#        Wlamp = load_Wlamp_calibrations_2024_6_7(dataset),
        Wlamp = load_Wlamp_calibrations_2025_3_28(dataset),
       # Wlamp = load_Wlamp_calibrations_2024_6_7(dataset),
        wavelength = load_wavelength_calibrations_2025_3_24(),
        )
    return(calibrations)
    
    
def run_T(dataFolder,sample,datasets,nSeg=10):
    '''
    - Define general options for data processing.
    - Run analysis to make .pdf, .jpg, and .json files 
    '''
    
    processingOptions= JouleHeatingProcessingOptions(
        timeLimits = timeLimitOptions(nTimeSegmentsForSmoothing=nSeg,
                                      t_limits4plot= [3.6e-6,7e-6], #[] for auto limits
                                     ),
        processPMT_Boolean = True,
        PMT = PMT_options(
            # raw = False,
            # OneColorPyrometry = True,
            # emissivityByHand_Boolean = False, 
            # emissivityByHand_Value_LeftRight = [1,1],
             PlanckFitWhenNoPlateau_Boolean = True, 
             Tlimits = [3000,5200],
            # dTdt_limits = [-500,800],
             dJdt_Tm = 0.01,
           # TwoParamPlanckBoolean = True,
            ),
        processE_Boolean = False,
        sample = sample,
        E = E_options(),
        autoAnalysisBoolean = False,
        process_photos_Boolean = True,
        photo = photo_options(datasets[-1].fileI, 
                lineout_Booleans_DirectPinhole = [True,True],
                #lineout_across_Boolean = True,
                pinhole_xy_matrix =[[[870,550],[590,590]], # xy Left, Right Direct
                                      [[800,620],[650,540]]], # xy Left, Right Pinhole
                xy_range_around_pinhole = [150,150],
                lineout_angle = 90, lineout_width_length = [3e-6,30e-6],
                T_center = 3000, circle_diameter = [], scale_bar = 10e-6,
             #   xlimits = [500,900], ylimits = [350,750],   
                color4FWHM = 'r',
                overlay_afh_Boolean = False,
                overlay_alpha = 0,
                )
        )
    
    #print(processingOptions.__dict__.keys())
    #print(processingOptions.photo.__dict__.keys())
    #oji
    
    ### PROCESS, PLOT, SAVE ##### 
    processedFileNames, allFigs = process_Seq(datasets, processingOptions)

    ### Postprocesssing (no need to process again)
    postprocess_JouleHeating(datasets,processingOptions)

      # Add annotations to Figs
  #  if processingOptions.processPMT_Boolean:
  #      add_Tm_80GPa_literature(datasets, allFigs)
 #   if processingOptions.processPMTvsE_Boolean:
  #      add_Ohta_2016_data(datasets,allFigs)
    
    save_all_plots_as_one(folder)
    
    return()

def list_datasets_by_search(folder,sample):
    '''
    - Define a folder, an example file plus file-specific analysis options, and a list of file numbers
    - Use list_datasets function to make a list of files + options using the file numbers from step 1
    - Edit the options as needed
    '''
    datasets = []
    
    if 1: # 5 us
        EachPMT = PMTempFile(Ch2use = np.r_[1:6],
                   timeRange2analyze = [3.8e-6,6.5e-6],
                    t2smooth = 1e-6,
                    PlanckFitWhenNoPlateau_trange = [5.0e-6,6e-6],
                    edgeCh_shows_ground_loop_Boolean = True,
                    saveOneFitAsMeltPlateau=False,
                        )
        OneDataSet = PicoScopeFileOptions(
                fileI = fileInfo(sample, folder, date = '2025-9-9'), 
                LeftPMT = copy.copy(EachPMT),
                RightPMT = copy.copy(EachPMT),
                Electrical = ElectricalFile(timeRange2analyze = [2e-6,2.5e-6])
                )

       # up_10reps_1 =  np.r_[3:6]
       # up_100reps = np.r_[6:8]
        #up_10reps = np.r_[10]
        up_3reps =np.r_[27:32]#[20:25,27:30]

        # #NEED NEW CALIBRATION
        ii = np.r_[
          # up_10reps_1,
          # up_100reps,
           #up_10reps_2,
         #  up_1reps,
           up_3reps,
          # up_10reps
            ]
        melt_shots = [29,30,31]
        
        datasets += list_datasets(OneDataSet,sample, ii)   

        for dd in datasets:
            dd.PMT_calibrations = load_PMT_calibrations(dd) #loads calibration to match
            iii = dd.fileI.file_number  
            for ddd in [dd.LeftPMT, dd.RightPMT]:
                if iii in [27,28,29,30,31]: ddd.timeRange2analyze = [3.8e-6, 7.8e-6]
            # #     #         di = iii-74
            # # #         ddd.timeRange2analyze = [(3.8-di/4)*1e-6,(6.6+di/4)*1e-6]
            if iii in melt_shots:
                for ddd in [dd.LeftPMT,dd.RightPMT]:
                    ddd.identify_Tm = True
                    ddd.identify_Tf = True 
                    ddd.PlanckFitWhenNoPlateau_trange = [4e-6,5.2e-6]
                                            
    return(datasets)
    
if __name__ == "__main__":
    '''
    - Make a list of files and file options. This can be done using either the "BY_SEARCH" function, or the "BY_HAND" function
    - Call the run_T function to define further analysis options, and to run analysis
    '''
    folder = load_base_folder() + "Ta/Ta_7th-cell-Sep-9-2025-57GPa/"

    sample = sampleInfo(DAC_name = "",
                        material='Ta', 
          pressure= 57, 
         T2mark = [4400,4500],
        )
    
   #datasets = list_datasets_by_hand(folder, sample)
    datasets = list_datasets_by_search(folder, sample)

    run_T(folder,sample,datasets)

    #print('Printing plots. Ctrl-c to close plots and return to command line.')
    #plt.show()
    #plt.close('all')
    
    
