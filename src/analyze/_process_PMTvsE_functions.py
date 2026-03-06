# -*- coding: utf-8 -*-
"""
Created on Mon Nov  1 16:39:10 2021

@author: Zack Geballe

Functions to support _process_PMTvsE.py
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import scipy.signal

from ._process_functions_general import gsFig, auto_mark_T_and_R

class PMTvsE_options:
    def __init__(self,  overlay_RT = 0,\
            overlay_pT = 1, plot_derivatives = False, plot_JmolK = True,
            Cp_limits = [], sequenceOfPDFsBoolean = False,Tlimits4plot = [],
            plimits4sequence=[0,20],CmaxLimits = [],h_limits = [], energy_limits = (None,None), dlogRdT_limits = (None,None),
            Rlimits_vs_temperature=(0,None),rho_limits_vs_temperature = (0,None),
            k_limits_vs_temperature = (0,None),
            label_subfigures_Boolean = True,figure_for_legend=False):
        self.overlay_RT = overlay_RT
        self.overlay_pT = overlay_pT
        self.plot_derivatives = plot_derivatives
        self.plot_JmolK = plot_JmolK
        self.sequenceOfPDFsBoolean = sequenceOfPDFsBoolean
        self.Tlimits4plot = Tlimits4plot 
        self.plimits4sequence = plimits4sequence
        self.Rlimits_vs_temperature = Rlimits_vs_temperature # Ohm
        self.rho_limits_vs_temperature = rho_limits_vs_temperature # uOhm cm
        self.k_limits_vs_temperature = k_limits_vs_temperature
        self.CmaxLimits = CmaxLimits
        self.h_limits = h_limits
        self.energy_limits = energy_limits
        self.dlogRdT_limits = dlogRdT_limits
        self.label_subfigures_Boolean = label_subfigures_Boolean
        self.figure_for_legend = figure_for_legend

class calorimetry_options:
    def __init__(self,file4L = 'DS 100', file_number_for_latent = 1, color_for_latent = (0, 0.7, 0),
                 time_for_latent = [4e-6,4.5e-6], T_for_latent = [2000,3000]):
        self.file_number_for_latent = file_number_for_latent
        self.time_for_latent = time_for_latent
        self.color_for_latent = color_for_latent
        self.T_for_latent  = T_for_latent

def time_overlap(tprimary,tsecondary):
    tstart = np.max([np.min(tprimary),np.min(tsecondary)])
    tend = np.min([np.max(tprimary),np.max(tsecondary)])
    i = np.where((tprimary>tstart) & (tprimary<tend))
    t = tprimary[i]
    return i,t;


def initialize_PMTvsE_gsFigs(pOpts_PMTvsE):

    d = {}
    labelSF = pOpts_PMTvsE.label_subfigures_Boolean
    if pOpts_PMTvsE.overlay_pT:
        d["p_and_T"] = gsFig(figN = 100,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
        d["p_and_T"].axes.append(d["p_and_T"].axes[0].twinx())
    if pOpts_PMTvsE.overlay_RT:
        d["R_and_T"] = gsFig(figN = 101,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    d["TR"] = gsFig(figN = 102,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    d["Trho"] = gsFig(figN = 103,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    # d["Trho_reduced"] = gsFig(figN = 104,figsize = (4.5,2.7),nrows = 1, ncols = 1,
    #             left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    # d["Tsigma"] = gsFig(figN = 105,figsize = (4.5,2.7),nrows = 1, ncols = 1,
    #             left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    d["Tk"] = gsFig(figN = 106,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    if pOpts_PMTvsE.figure_for_legend:
        d["legend"] = gsFig(figN = 107,figsize = (4.5,5),nrows = 1, ncols = 1,
                left=0.9,bottom = 0.1,top = 0.2, right = 1.0)  
        # d["legend"].axes[0].set_axis_off()
    # d["dlogRdT"] = gsFig(figN = 108,figsize = (4.5,5),nrows = 2, ncols = 1,
    #             left=0.3,bottom = 0.2,top = 0.8, right = 0.8)  
    # d["d2logRdT2"] = gsFig(figN = 109,figsize = (4.5,5),nrows = 2, ncols = 1,
    #             left=0.3,bottom = 0.2,top = 0.8, right = 0.8)  
    d["TE"] = gsFig(figN = 110,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    d["Th"] = gsFig(figN = 111,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  
    d["CpT"] = gsFig(figN = 112,figsize = (4.5,2.7),nrows = 1, ncols = 1,
                left=0.2,bottom = 0.2,top = 0.8, right = 0.8)  

    return(d)

def save_PMT_vs_Electrical_figs(pOpts,folder,PMTvsE_axes,fileI,sequenceBoolean=True):
    # ff2save= '%s-up-to-%.3i_'% (OneDataSet.fileI.fnameSequence, OneDataSet.fileI.file_number)
    base_name = fileI.fnameSequence
    aa = PMTvsE_axes
    for name in aa:
        plt.figure(aa[name].figN)
        auto_mark_T_and_R(aa[name],fileI)
        fEndings = ['.pdf']
        if sequenceBoolean:#processingOptions.PMT.sequenceOfPDFsBoolean:
            fEndings = ['.jpg']
            base_name = fileI.fname_up_to
        else:
            fEndings = ['.pdf']
            base_name = fileI.fnameSequence
        base2 = base_name+'PMTvsElectrical'+name
        for fEnding in fEndings:
            name2save = base2+fEnding
            plt.savefig(folder+name2save, dpi = 200, bbox_inches = "tight",transparent = False)
            print('Saved',name2save)
    return

