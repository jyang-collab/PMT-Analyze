"""
Created on Mon Nov  1 16:38:25 2021

@author: Zack Geballe

Functions to support analysis of electrical data
""" 

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from scipy.signal import butter, lfilter, freqz
from scipy.interpolate import interp1d #for interpolation

from ._process_functions_general import gsFig, auto_mark_T_and_R
        
class ElectricalFile:
    def __init__(self, folder='',fname= '', timeRange2analyze = [2e-6,4e-6], tIndices4Vf=[], t2smooth=0.25e-6,
                 n2smooth=[], Ch2use= np.r_[0,1,2], Rb=1, attenuation_dB = [20,20,0,0],switch_Vplus_Vminus_Boolean=False):
        self.folder = folder
        self.fname = fname
        self.timeRange2analyze = timeRange2analyze
        self.tIndices4Vf = tIndices4Vf
        self.t2smooth = t2smooth
        self.n2smooth = n2smooth
        self.Ch2use = Ch2use
        self.Rb = Rb
        self.attenuation_dB = attenuation_dB # Will overwrite entry [2] in processE.py using json data
        self.switch_Vplus_Vminus_Boolean = switch_Vplus_Vminus_Boolean
        
class E_options:
    def __init__(self, showLegends = 0, plotRaw = 1, plotResistancePower = 1, plotPowerEnergy= 0,
                  plotCh4 = 0, zeroVtimeRange = 0,
                sequenceOfPDFsBoolean = False, Ilimits4sequence = [0, 10], Vlimits4sequence = [0,10],
                Rlimits = [], timeLimits = [],
                label_subfigures_Boolean = True,
                filter_I_and_V_Boolean  = False,
                plot_narrow_electrical_and_Planck = False):
        self.showLegends = showLegends
        self.plotRaw = plotRaw
        self.plotResistancePower = plotResistancePower
        self.plotPowerEnergy = plotPowerEnergy
        self.plotCh4 = plotCh4
        self.zeroVtimeRange = zeroVtimeRange
        self.sequenceOfPDFsBoolean = sequenceOfPDFsBoolean
        self.Ilimits4sequence = Ilimits4sequence
        self.Vlimits4sequence = Vlimits4sequence
        self.timeLimits = timeLimits
        self.Rlimits = Rlimits
        self.label_subfigures_Boolean = label_subfigures_Boolean
        self.filter_I_and_V_Boolean = filter_I_and_V_Boolean 
        self.plot_narrow_electrical_and_Planck = plot_narrow_electrical_and_Planck

def initialize_Electrical_gsFigs(EOpts):
    d = {}
    plt.rcParams.update({'font.size': 14})
    if EOpts.plotRaw:
        d["raw"] = gsFig(figN = 10,figsize = (5,3),nrows = 1,ncols = 1,
            wspace=0.5,hspace = 0.4,\
                left=0.2,bottom = 0.2,top = 0.9, right = 0.8,
                label_subfigures_Boolean = EOpts.label_subfigures_Boolean)  
         
    d["IV"] = gsFig(figN = 11, figsize=(5, 5.5), nrows=2, ncols=1, 
        wspace=0.5,hspace = 0.4,\
            left=0.2,bottom = 0.2,top = 0.9, right = 0.8,
            label_subfigures_Boolean = EOpts.label_subfigures_Boolean)  
        
    if EOpts.plotResistancePower:
            #d["R"] = gsFig(figN = 12,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                #left=0.2,bottom = 0.2,top = 0.8, right = 0.8) 
            d["Rp"] = gsFig(figN = 12, figsize=(5, 5.5), nrows=2, ncols=1, 
                            wspace=0.5,hspace = 0.4,\
                                left=0.2,bottom = 0.2,top = 0.9, right = 0.8,
                            label_subfigures_Boolean = EOpts.label_subfigures_Boolean) 
    if EOpts.plotPowerEnergy:
            d["pE"] = gsFig(figN = 13, figsize=(5, 5.5), nrows=2, ncols=1, 
                            wspace=0.5,hspace = 0.4,\
                                left=0.2,bottom = 0.2,top = 0.9, right = 0.8,
                            label_subfigures_Boolean = EOpts.label_subfigures_Boolean) 
    return(d)


def saveElectricalFigs(processingOptions,folder,E_axes,fileI,sequenceBoolean=True):
    aa = E_axes
    base_name = fileI.fnameSequence
    for name in aa:
        plt.figure(aa[name].figN)
        auto_mark_T_and_R(aa[name],fileI)
        if sequenceBoolean:#processingOptions.PMT.sequenceOfPDFsBoolean:
            fEndings = ['.jpg']
            base_name = fileI.fname_up_to
#            base_name = '%s-up-to-%3f' % (base_name, fileI.)
        else:
            fEndings = ['.pdf']
            base_name = fileI.fnameSequence
        base2 = base_name+'Electrical'+name
        for fEnding in fEndings:
            name2save = base2+fEnding
            plt.savefig(folder+name2save, dpi = 200, bbox_inches = "tight",transparent = False)
            print('Saved',name2save)
    return

if __name__ == "__main__":
    print('Work in progress.')
