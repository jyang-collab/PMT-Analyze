# -*- coding: utf-8 -*-
"""
Created on Mon Nov  1 16:33:27 2021

@author: Zack Geballe

This file calls individual processing funtions for...
- temperature-vs-time analysis using PMT data
- electrical analysis 
- combined temperature-electrical analysis
- temperature-vs-distance analysis using FLIR camera data

Called by: "analyze_TR..." files
"""
import copy

from ._process_E import plot_Electrical
from ._process_PMT import plot_PMT_Temperature,  edit_PMT_plots
from ._process_PMTvsE import plot_PMTvsE
from ._process_photos import plot_FLIR, initialize_FLIR_gsFigs, saveFLIRFigs
from ._process_functions_general import fileInfo, load_metadata, saveProcessedJSON, clear_folders_for_Zenodo
from ._process_Picoscope_functions import PicoScopeFileOptions
from ._process_PMT_functions import *
from ._process_E_functions import *
from ._process_PMTvsE_functions import *

def find_ii4Experiment(OneDataSet,processingOptions, iStart = 1):
    import os.path
    folder = OneDataSet.fileI.folder
    name2search = '%s_%s' % (OneDataSet.fileI.date, processingOptions.sample.DAC_name)
    file_number = iStart
    ii = []
    while file_number < 100:
        file = '%s_%.3i_Electrical.json' % (name2search, file_number)
        if os.path.exists(folder+file):
            print('Found', folder+file)
            ii.append(file_number)
            file_number += 1
        else:
            return(ii)
    return(ii)

def list_datasets(OneDataSet, sample, ii4Experiment):
    dataSets = []
    if isinstance(ii4Experiment,int): ii4Experiment = [ii4Experiment]
    for i in ii4Experiment:
        NewDataSet = copy.deepcopy(OneDataSet)
        NewDataSet.fileI = fileInfo(sample=sample, folder = OneDataSet.fileI.folder, 
             metadata_by_hand = OneDataSet.fileI.metadata_by_hand ,
             date = OneDataSet.fileI.date, file_number = int(i))
        dataSets.append(NewDataSet)
    if len(dataSets) == 0:
        raise Exception('No datasets found by search.')
    return(dataSets)

def set_colors4plot(dataSet):
    if len(dataSet) > 0:
        from matplotlib import cm
        from cycler import cycler
        nColors = len(dataSet)
        Zcolors = cm.hot(np.linspace(0, 0.65, nColors))
        plt.rc('axes', prop_cycle=(cycler(color=Zcolors)))
       # print('Zcolors in _process_Sequence',Zcolors)
    else:
        raise Exception('No data files, so no colors created for plots.')
    return(Zcolors)

def choose_Tlimits(sample):
    return(list(sample.T2mark + np.r_[-200,200]))

def initialize_all_Figs(processingOptions):
    allFigs = {}
    ### Initialize figures and axes ####
    if processingOptions.processPMT_Boolean:
        allFigs["PMT"] = initialize_PMTemp_gsFigs(processingOptions.PMT)
    if processingOptions.processE_Boolean:
        allFigs["E"] = initialize_Electrical_gsFigs(processingOptions.E)
    if processingOptions.processPMTvsE_Boolean:
        allFigs["PMTvsE"] = initialize_PMTvsE_gsFigs(processingOptions.PMTvsE)
    if processingOptions.process_photos_Boolean:
        allFigs["FLIR"] = initialize_FLIR_gsFigs(processingOptions.photo)
    return(allFigs)

def process_Seq(dataSets, processingOptions):
    if len(dataSets) == 0:
        raise Exception('No datasets listed. Quitting...')
    set_colors4plot(dataSets)
    if len(dataSets) > 0:
        processingOptions.multipleDataSets = True
    else:
        processingOptions.multipleDataSets = False

    allFigs = initialize_all_Figs(processingOptions)

    ## Process electrical, PMT, and combined
    n_max = len(dataSets)
    dataFilesList = []
    processedFileNames = []
    folder = dataSets[0].fileI.folder 
    clear_folders_for_Zenodo(folder)
    for ii in np.r_[0:len(dataSets)]:
        OneDataSet = dataSets[ii]
        print('############ \nProcessing %s' % OneDataSet.fileI.fnameRaw)
        OneDataSet.metadata = load_metadata(OneDataSet.fileI)
        if processingOptions.processE_Boolean and OneDataSet.ElectricalBoolean:
            plot_Electrical(OneDataSet,processingOptions,allFigs["E"])

        if processingOptions.processPMT_Boolean:
            if OneDataSet.LeftPMTBoolean:
                plot_PMT_Temperature(OneDataSet, processingOptions, allFigs["PMT"],'LeftPMT',n_datasets = len(dataSets))
            if OneDataSet.RightPMTBoolean:
                plot_PMT_Temperature(OneDataSet, processingOptions, allFigs["PMT"],'RightPMT',n_datasets = len(dataSets))
            #dataFilesList.append(PMTlist)

        if processingOptions.processPMTvsE_Boolean:
            plot_PMTvsE(OneDataSet,processingOptions,allFigs["PMTvsE"])
            
        if processingOptions.process_photos_Boolean:
            if processingOptions.photo.fnameRaw4photo == OneDataSet.fileI.fnameRaw or processingOptions.photo.process_all_Boolean: # Plot photos from selected iExperiment
                plot_FLIR(OneDataSet,processingOptions,allFigs["FLIR"])

        if 1:#processingOptions.processPMT_Boolean :
            '''Save processed data'''
            processedFileNames.append(saveProcessedJSON(processingOptions,OneDataSet))
            ''' Option to save file for sequence in presentation '''
            if processingOptions.processPMT_Boolean:
                if processingOptions.PMT.sequenceOfPDFsBoolean:
                    savePMTfigs(processingOptions,folder,allFigs["PMT"],OneDataSet.fileI,sequenceBoolean=True)
            if processingOptions.processE_Boolean:
                if processingOptions.E.sequenceOfPDFsBoolean:
                    saveElectricalFigs(processingOptions,folder,allFigs["E"],OneDataSet.fileI,sequenceBoolean=True)
            if processingOptions.processPMTvsE_Boolean:
                if processingOptions.PMTvsE.sequenceOfPDFsBoolean:
                    save_PMT_vs_Electrical_figs(processingOptions,folder,allFigs["PMTvsE"],OneDataSet.fileI,sequenceBoolean=True)
            if processingOptions.process_photos_Boolean:
                if processingOptions.photo.sequenceOfPDFsBoolean:
                    #WARNING: VERY JANKY CODE
                    pOpts2 = copy.copy(processingOptions)
                    pOpts2.photo.fnameRaw4photo = OneDataSet.fileI.fnameRaw
                    # print(processingOptions.photo.fnameRaw4photo)
                    # print(pOpts2.photo.fnameRaw4photo)
                    plot_FLIR(OneDataSet,processingOptions,allFigs["FLIR"])
                    saveFLIRFigs(processingOptions,folder,allFigs["FLIR"],OneDataSet.fileI,sequenceBoolean = True)
        
    edit_PMT_plots(allFigs,processingOptions)

    #Save using name from first file in sequence
    print('Output folder: %s' % (folder))
    if processingOptions.processE_Boolean:
        saveElectricalFigs(processingOptions,folder,allFigs["E"],OneDataSet.fileI)
    if processingOptions.processPMT_Boolean:
        savePMTfigs(processingOptions,folder,allFigs["PMT"],OneDataSet.fileI)
    if processingOptions.processPMTvsE_Boolean:
        save_PMT_vs_Electrical_figs(processingOptions,folder,allFigs["PMTvsE"],OneDataSet.fileI)
    if processingOptions.process_photos_Boolean:
        saveFLIRFigs(processingOptions,folder,allFigs["FLIR"],OneDataSet.fileI)
        
    return(processedFileNames,allFigs)

    