"""
Created on Mon Nov  1 16:16:35 2021
@author: Zack Geballe

Code to analyze temperature without choosing too many analysis parameters.
There is an option for use to call this code during the data collection loop.

"""

from _analyze_TR_functions import *

def load_PMT_calibrations(dataset):
    calibrations = PMT_calibrations(Wlamp = load_Wlamp_calibrations_2022_9_15(dataset), 
                             wavelength = load_wavelength_calibrations_2022_9())
    return(calibrations)


def run_T_Auto(dataFolder,sample,OneDataSet,ii,nSeg=10):
    processingOptions= JouleHeatingProcessingOptions(
        timeLimits = timeLimitOptions(nTimeSegmentsForSmoothing=nSeg),
        processPMT_Boolean = True,
        PMT = PMT_options(
            raw=0,
            OneColorPyrometry=1,
            emissivityByHand_Boolean = True,
            emissivityByHand_Value_LeftRight = [1,1],
            ),
        processE_Boolean = False,
        sample = sample,
        E = E_options(),
        autoAnalysisBoolean = True) 

    #dataSets = list_dataSets(OneDataSet,processingOptions, ii)
    datasets = list_datasets(OneDataSet,sample, ii)
    for dd in datasets:
        dd.PMT_calibrations=load_PMT_calibrations(dd)
    

    ### PROCESS, PLOT, SAVE ##### 
    processedFileNames, allFigs = process_Seq(datasets,  processingOptions)
    
    return()

if __name__ == "__main__":
    folder = load_base_folder() +'AmbientP/Oct2022-Dec2022/'
    sample = sampleInfo(DAC_name = 'stump6', material='Ir')
    OneDataSet = PicoScopeFileOptions(
                    fileI = fileInfo(sample, folder, 
                    date = '2022-10-3'),
                    LeftPMTBoolean = False,
                    RightPMT = PMTempFile(
                        Ch2use = np.r_[1:6],
                        ), 
                   Electrical = ElectricalFile()
                   )
    ii = [48]
  
    run_T_Auto(folder,sample,OneDataSet,ii)

    #print('Printing plots. Ctrl-c to close plots and return to command line.')
    #plt.show()
    #plt.close('all')
