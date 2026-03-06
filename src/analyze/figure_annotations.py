# -*- coding: utf-8 -*-
"""
Created on Thu Jun  9 10:26:57 2022

@author: Zack Geballe
"""

import numpy as np
import matplotlib.pyplot as plt
import pdb
import json
from matplotlib import cm
from scipy import interpolate

from calibrations._load_PMT_calibration_functions import load_base_folder
from ._process_functions_general import r_300K_for_reduction
# from analyze._process_functions_general import rainbow4plotting
from analyze._process_Sequence import set_colors4plot
from EOS_and_XRD._EOS import EOS_table, total_pressure,\
load_P_VperFU_by_EOS, BM3orVinet, load_EOS, Komabayashi_2014_Tmelt,\
Komabayashi_2014_EOS
from .Secco_group_data import load_Yong_2019, load_Silber_2018_by_eye
from .Ohta_group_data import Ohta_2016_data, Suehiro_2019_data,\
Ohta_2016_external_heater, Hasegawa_2024, Ohta_2025_Fe_12Ni_13Si
from .Andrault_2025 import Andrault_2025_data
from .Zhang_data import Zhang_2020_PRL
from ._plot_processed_data import color_by_pressure

import os
if os.path.exists('/Users/zgeballe/'):
    import sys
    sys.path.insert(0, "/Users/zgeballe/Google Drive/Shared drives/PMT Temperature Table/Fe_melting/")
    from shock_melting import load_shock_EOSs, plot_Cv_from_shock_EOS, add_Cv_1bar

EOS = load_EOS('hcp-Fe')

def add_Pt_62GPa_Geballe2021(annotation_dict):
    datasets = annotation_dict["datasets"]
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    gsFig2use = allFigs["PMT"]["OneColorPyrometry"]
    plt.figure(gsFig2use.figN)

    Zcolors = set_colors4plot(np.r_[0:10])
    cc = set_colors4plot(np.r_[0:4]); Zcolors = [cc[2],cc[2],cc[3],cc[3]]
#    colors = rainbow4plotting(10)
    Pt_folder = load_base_folder()+'Pt/Pt_Goncharov_lab_processed/'
    print('Loading Pt data from ', Pt_folder)
    pixel_limits4smoothing = [10,1290]
    aaa = np.array([
        [30,0],
        [31,0],
        [32,0],
        [33,0],
        # [34,0],
        # [35,1],#US
        # [36,0],
        # [37,0],
        # [40,0],
        # [41,0],
        # [42,0],
        # [43,1], #US
        ])
    iExperiment_Pt = aaa[:,0]
    iiSide = aaa[:,1]
    n_plotted_LR = [0,0]
    for ii, iSide in zip(iExperiment_Pt,iiSide):
        iSide2use = np.mod(iSide+1,2)
        gsFig2use = allFigs["PMT"]["OneColorPyrometry"]
        plt.figure(gsFig2use.figN)
        if iSide == 0:
            side = 'DS'
        else:
            side = 'US'
        fname = 'Pt62GPa_22Aug2018_%s_0%i_corZ_It_curves.json' % (side,ii)
        f = open(Pt_folder+fname)
        data = json.load(f)
        T1color = data["T1color"]
        tt = data["t4T1color"]
        plt.gcf().sca(gsFig2use.axes[iSide2use])
        plt.plot(tt,T1color,color=Zcolors[n_plotted_LR[iSide2use]],alpha = alpha)
        print('Plotted',fname)
        plt.ylim(1500,6200)
        plt.ylim(1500,4400)
        plt.xlim(3,8)
        n_plotted_LR[iSide2use] += 1

        if 1: # Translate .json files
            data2 = {}
            fname2 =  '2018-8-22_Pt62GPa_STREAK_0%i_processed.json' % ii
            old_new_scale = [
                ['t4T1color','RightPMT..time filtered',1e-6],
                # ['t4I','RightPMT..time for streak V14',1e-6], # LOOKS REDUNDANT
                ['I14', 'RightPMT..V14',1],
                ['I14_filtered','RightPMT..V14f',1],
                ['dI14dt','RightPMT..dV14fdt',1],
                ['T1color','RightPMT..Pyrometry temperature',1],
                ['dTdt','RightPMT..dTdt',1]
                ]
            for i, info in enumerate(old_new_scale):                
                old,new,scale = info
                data2[new] = list(np.array(data[old])*scale)
                # print('len',len(data2[new]))
            if ii in [30,31]: nHeatingReps = 10
            elif ii in [32,33]: nHeatingReps = 1
            else: raise Exception('Not sure how many reps')
            data2['nHeatingReps']= nHeatingReps
            data2['pressure'] = data['P0']
            with open(Pt_folder+fname2, 'w') as write_file:
                json.dump(data2, write_file)
            print('Saved',fname2)
    name2save = '%sOneColorPyrometry_annotated.pdf' %(datasets[-1].fileI.fnameSequence)
    plt.savefig(datasets[-1].fileI.folder+name2save,bbox_inches = "tight",transparent = False)
    print('Saved',name2save)
    return()

def add_shock_EOS_Cv(allFigs):
    plt.figure(allFigs["PMTvsE"]["CpT"].figN)
    ax0 = allFigs["PMTvsE"]["CpT"].axes[0]
    for dd in load_shock_EOSs():
        plot_Cv_from_shock_EOS(dd)
    return()

def add_1bar_element_Cv(allFigs):
    plt.figure(allFigs["PMTvsE"]["CpT"].figN)
    ax0 = allFigs["PMTvsE"]["CpT"].axes[0]
    add_Cv_1bar(elements = ['Mo','W'],mark_Tm=False) #['Nb','Ta','Mo','W','Os']
    return()
    
def add_Tm_80GPa_literature(annotation_dict):
    datasets = annotation_dict["datasets"]
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    ## Annotate dT/dt plots with 80 GPa literature data
    TdTyear = np.array([
        [3718.3       ,  200.        , 1987.        ],
       [2662.51585053,   85.10866131, 1990.        ],
       [2844.44327548,  145.92629236, 1993.        ],
       [2925.41744996,   96.25164471, 1994.        ],
       [2855.61504425,  198.60619469, 2008.        ],
       [3007.38095238,  115.        , 2013.        ],
       [3456.        ,  100.        , 2013.3       ],
       [2760.        ,  160.        , 2015.        ],
       [3088.99149383,  120.        , 2016.        ],
       [3281.79322054,  200.        , 2018.        ],
       [2890.        ,  144.81481481, 2019.        ],
       [2840.625     ,  189.125     , 2020.        ],
       [3416.36521739,  150.        , 2021.        ]])
    gsFig2use = allFigs["PMT"]["OneColorPyrometry"]
    plt.figure(gsFig2use.figN)
    T,dT,year = np.hsplit(TdTyear,3)
    for j in [2,3]:
        plt.gcf().sca(gsFig2use.axes[j])
        # plt.xlim(2500,4000)
        for i in np.r_[0:len(T)]:
            plt.errorbar(T[i],1300+(len(T)-i)*50,xerr=dT[i],fmt='k.',alpha = alpha)
            
    name2save = '%sOneColorPyrometry_annotated.pdf' %(datasets[-1].fileI.fnameSequence)
    plt.savefig(datasets[-1].fileI.folder+name2save,bbox_inches = "tight",transparent = False)
    print('Saved',name2save)
    return()

def k_from_rho(T,rho,drho = None):
    Lorenz = np.pi**2/3.0 * (1.380649e-23 / 1.60217663e-19)**2
    k = Lorenz * T/rho
    if isinstance(drho,np.ndarray):
        dk_hi = (Lorenz * T)/(rho-drho) -k
        dk_low = k - (Lorenz * T)/(rho+drho) 
    else:
        dk_hi = None
    return(k,dk_hi)

def Bloch_Gruneisen(T, D, Theta, n):
    zz = np.linspace(0.01,Theta/T,100)
    rho = D*(T/Theta)**n * np.trapz(zz**n/(np.exp(zz)-1)/(1-np.exp(-zz)),zz)
    return(rho) 

def load_PP_VV():
    PP,VV = load_P_VperFU_by_EOS('hcp-Fe', Pmin=0, Pmax = 350, min_VbyV0=0.4)
    if 0:
        f = interpolate.interp1d(PP,VV)
        print('V-by-V 125-by-116GPa', f(125)/f(116))
        quit()
    return(PP,VV)

def reduce_P_to_300K(P,T):
    PP, VV = load_PP_VV()
    P_300K = P # Starting guess
    if isinstance(P_300K,object):
        P_300K = np.array([P for P in P_300K])
        T = np.array([T1 for T1 in T])
        # P_300K = P_300K.astype(float)
        # pdb.set_trace()
    for i in np.r_[0:3]:
        print('P',P)
        print('T',T)
        print('PP',PP)
        print('VV',VV)
        try:
            V = interpolate.interp1d(PP,VV)(P_300K) * EOS.n_fu_per_V
        except:
            pdb.set_trace()
        P_thermal = total_pressure(EOS,V,T) - P_300K
        P_300K = P - P_thermal 
        # To see that this converges immediately...
        # print('P_300K guess:', P_300K)
    return(P_300K)

def calc_P_total(P_300K,T):
    PP, VV = load_PP_VV()
    V_300K = interpolate.interp1d(PP,VV)([P_300K])[0] * EOS.n_fu_per_V
    return(total_pressure(EOS,V_300K,T))
    # return(total_pressure(EOS,V,T)[0])

class r_v_T_set:
    '''
    Load a set of rho(T) data at one P (or a small range of P)
    '''
    def __init__(self, 
        resistivity = {'r':[1]}, #dr_plus, dr_minus
        thermal_conductivity = None, 
        temperature = {'T':300},
        pressure = {'P':0},
        fmt = '.-',
        lw = 1.5,
        ms = 6,
        # color = 'purple',
        color = 'b', #2026-01-01
        # color = "k",
        label=None):
        self.fmt = fmt
        self.ms = ms
        self.lw = lw
        self.color = color
        self.label = label
        # def array_to_list(attr,key):
        #     if key in attr:
        #         if isinstance(attr[key], np.ndarray):
        #             attr[key] = list(attr[key])
        #     return(attr)
        # resistivity = array_to_list(resistivity,'r')

        def val_to_len_r_list(attr,key):
            if key in attr:
                if not(isinstance(attr[key],list) or isinstance(attr[key],np.ndarray)):
                    attr[key] = [attr[key]]*len(resistivity['r'])    
                return(attr)
        ## RESISTIVITY
        k2 = ['dr+','dr-']
        if 'dr' in resistivity:
            for key in k2:
                resistivity[key] = resistivity['dr']
        for key in k2:
            if not(key in resistivity):
                resistivity[key] =  [0]*len(resistivity['r'])
        ## TEMPERATURE
        print(temperature['T'])
        temperature = val_to_len_r_list(temperature,'T')

        # if not(isinstance(temperature['T'],list) or isinstance(temperature['T'],np.ndarray) ):
        #     temperature['T'] = [temperature['T']]*len(resistivity['r'])
        for key in ['dT+','dT-']:
            if not(key in temperature):
                if 'dT' in temperature:
                    temperature[key] = temperature['dT']
                else:
                    temperature[key] = [0]*len(temperature['T'])

        ## PRESSURE
        if 'P_300K' in pressure:
            pressure = val_to_len_r_list(pressure,'P_300K')
            P2 = calc_P_total(pressure['P_300K'],temperature['T'])
            # if not(isinstance(pressure['P_300K'],list) or isinstance(pressure['P_300K'],np.ndarray)):
            #     pressure['P_300K'] = [pressure['P_300K']]*len(resistivity['r'])            
            # P3 = [calc_P_total(pressure['P_300K'],T) for T in temperature['T']]
            pressure['P'] = P2
        pressure = val_to_len_r_list(pressure,'P')
        # if not(isinstance(pressure['P'],list) or isinstance(pressure['P'],np.ndarray)):
        #     pressure['P'] = [pressure['P']]*len(resistivity['r'])
        for key in ['dP+','dP-']:
            if not(key in pressure):
                if 'dP' in pressure:
                    pressure[key] = pressure['dP']
                else:    
                    pressure[key] = [0]*len(pressure['P'])
        self.resistivity = resistivity
        self.temperature = temperature
        self.pressure = pressure
        if thermal_conductivity != None:
            k2 = ['dk+','dk-']
            if 'dk' in thermal_conductivity:
                for key in k2:
                    thermal_conductivity[key] = thermal_conductivity['dk']
            for key in k2:
                if not(key in thermal_conductivity):
                    thermal_conductivity[key] =  [0]*len(thermal_conductivity['k'])
        self.thermal_conductivity = thermal_conductivity

def print_non_serializable_values(data_dict):
    """
    Prints non-serializable values in a dictionary for json.dumps.

    Args:
        data_dict (dict): The dictionary to check.
    """
    non_serializable_keys = []
    for key, value in data_dict.items():
        try:
            json.dumps(value)
        except TypeError:
            print("non-serializable key:", key)
            print("non-serializable value:", value)
            non_serializable_keys.append(key)
    if len(non_serializable_keys):
        print(f"Keys with non-serializable values: {non_serializable_keys}")
        print("Quitting before json.dumps error...")
        quit()
    return

def add_to_plots(heat_runs,annotation_dict,plot_r_Boolean=True):
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    # first_plotted_run = True
    Pmax_plotted = []
    json_data_list = []
    for i_r, rrr in enumerate(heat_runs):
        T = np.array(rrr.temperature['T'])
        T_hi = T + np.array(rrr.temperature['dT+'])
        T_lo = T - np.array(rrr.temperature['dT-'])
        P_0 = reduce_P_to_300K(rrr.pressure['P'],rrr.temperature["T"])
        # P_0 = [reduce_P_to_300K_OLD(rrr.pressure['P'][i],rrr.temperature['T'][i]) for i in np.r_[0:len(rho)]]
        if plot_r_Boolean:
            rho = np.array(rrr.resistivity['r'])
            rho_hi = rho + np.array(rrr.resistivity['dr+'])
            rho_lo = rho - np.array(rrr.resistivity['dr-'])
            rho_reduced = rho/r_300K_for_reduction(P_0)
            # rho_reduced = [rho[i]/r_300K_for_reduction(P_0[i]) for i in np.r_[0:len(rho)]] 
            rho_reduced_hi = rho_reduced * rho_hi/rho 
            rho_reduced_lo = rho_reduced * rho_lo/rho

        if rrr.thermal_conductivity == None:
            # Calculate k, dk+/-
            Lorenz = np.pi**2/3.0 * (1.380649e-23 / 1.60217663e-19)**2
            k = Lorenz * T/rho
            k_hi = Lorenz * T_hi/rho_lo
            k_lo = Lorenz * T_lo/rho_hi
            rrr.thermal_conductivity = {"k":k,
                "dk+": k_hi-k,
                "dk-": k-k_lo}
        
        k = rrr.thermal_conductivity["k"]
        k_hi = k + rrr.thermal_conductivity["dk+"]
        k_lo = k - rrr.thermal_conductivity["dk-"]

        if color_scheme:
            color = color_by_pressure(annotation_dict,P_0[0])
        else:
            color = rrr.color

        data_plotted = {"P_300K":list(P_0.astype(float))}
        if max(P_0) >= pressure_range[0] and min(P_0) <= pressure_range[1]:
            if plot_r_Boolean:
                # Change units for plotting
                rho*=1e8 
                rho_hi*=1e8 
                rho_lo*=1e8
                plt.figure(allFigs["PMTvsE"]["Trho"].figN)
                plt.plot(T,rho,rrr.fmt,color=color,ms=rrr.ms,lw = rrr.lw, alpha = alpha) 
                for key in ["T","rho"]:
                    data_plotted[key] = list(locals()[key].astype(float))
                # Error bars by hand
                if max(rrr.resistivity["dr+"])>0:
                    for i in np.r_[0:len(T)]: 
                        plt.plot([T_hi[i],T_lo[i]],[rho[i],rho[i]],'-',lw=rrr.lw,color=color,alpha = alpha)
                        plt.plot([T[i],T[i]],[rho_hi[i],rho_lo[i]],'-',lw=rrr.lw,color=color,alpha = alpha)
                    for key in ["T_hi","T_lo","rho_hi","rho_lo"]:
                        data_plotted[key] = list(locals()[key].astype(float))
                    # data_plotted["T_hi":T_hi,"T_lo":T_lo,"rho_hi":rho_hi,"rho_lo":rho_lo]
                if "Trho_reduced" in allFigs["PMTvsE"]:
                    plt.figure(allFigs["PMTvsE"]["Trho_reduced"].figN)
                    plt.plot(T,rho_reduced,rrr.fmt,color=color,ms=rrr.ms,lw=rrr.lw,alpha = alpha) 
                    # # Error bars by hand
                    for i in np.r_[0:len(T)]: 
                        plt.plot([T_hi[i],T_lo[i]],[rho_reduced[i],rho_reduced[i]],'-',lw=rrr.lw,color=color,alpha = alpha)
                        plt.plot([T[i],T[i]],[rho_reduced_hi[i],rho_reduced_lo[i]],'-',lw=rrr.lw,color=color,alpha = alpha)
            
            plt.figure(allFigs["PMTvsE"]["Tk"].figN)
            for key in ["T","k"]:
                data_plotted[key] = list(locals()[key].astype(float))
            plt.plot(T,k,rrr.fmt,lw=rrr.lw,color=color,ms=rrr.ms,alpha = alpha) 
            # Error bars by hand
            try:
                max(rrr.thermal_conductivity["dk+"])>0
            except:
                pdb.set_trace()

            if max(rrr.thermal_conductivity["dk+"])>0:
                for i in np.r_[0:len(T)]: 
                    plt.plot([T_hi[i],T_lo[i]],[k[i],k[i]],'-',lw=rrr.lw,color=color,alpha = alpha)
                    plt.plot([T[i],T[i]],[k_hi[i],k_lo[i]],'-',lw=rrr.lw,color=color,alpha = alpha)
                for key in ["T_hi","T_lo","k_hi","k_lo"]:
                    data_plotted[key] = list(locals()[key].astype(float))
            Pmax_plotted.append(max(P_0))
            label = rrr.label
            ms = rrr.ms
            fmt = rrr.fmt
            lw = rrr.lw
            json_data = {"label":label,"ms":ms,"fmt":fmt,"color":color,"alpha":alpha,
                "Pmax_plotted":Pmax_plotted,
                "data_plotted":data_plotted,
                }
            json_data_list.append(json_data)
    if len(json_data_list):
        folder = annotation_dict["datasets"][-1].fileI.folder + "most_recent_jsons/"
        # fname = "literature_%s_run%.2d.json" % (label,i_r)
        fname = "literature_%s.json" % label
        for d in json_data_list:
            print_non_serializable_values(d) #debugging
        with open(folder+fname, 'w') as write_file:
            json.dump(json_data_list, write_file)
        print('Saved %s in %s' % (fname, folder))
    if len(Pmax_plotted):
        add_to_legend(annotation_dict,allFigs,
            {"x":T,"y":k,
            "Pmax_plotted":Pmax_plotted,
            "label":label,
            "fmt":fmt,
            "ms":ms,
            "lw":lw,
            "color":color})
    return()

def add_Pozzo_papers(annotation_dict):
    add_Pozzo_2013_Fe_liquid(annotation_dict)
    add_Pozzo_2016_hcp_Fe(annotation_dict)
    # add_Pozzo_2022_FeSi04(annotation_dict)
    # add_Pozzo_2022_FeSi15(annotation_dict)
    # add_Pozzo_2013_Fe_Si10_O08(annotation_dict)
    # add_Pozzo_2013_Fe_Si08_O13(annotation_dict)
    return()

def add_Pozzo_2016_hcp_Fe(annotation_dict):
    dd = np.array([[97, 85, 73, 68, 63, 59], # P
                [4350, 3350, 2350, 1850, 1350, 850], # T 
                [0.716, 0.653, 0.527, 0.424, 0.321, 0.200], # rho(uOhm m)
                [0.002, 0.003, 0.004, 0.003, 0.003, 0.002], # drho
                ]).T
    dd = np.flipud(dd) # So that 97 GPa is final point, but it is still at P_300K = 59.8
    heat_runs = [r_v_T_set(
            resistivity ={
                'r':dd[:,2]*1e-6,
                'dr':dd[:,3]*1e-6},
            pressure={'P':dd[:,0]},
            temperature={'T':dd[:,1]},
            fmt = 'd-',
            # color = 'm', # 2026-01-01
            color = 'purple',
            # color='b',
            # color = "greenyellow",
            label = 'Pozzo 2016'
            )]
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Pozzo_2022_FeSi04(annotation_dict):
    dd = np.array([# T, P, rho, drho, k, dk, L
            [4350, 99, 0.766,0.002, 154.3,0.5, 2.72],
            [3350, 86, 0.730,0.002, 125.7,0.3, 2.74],
            [2350, 75, 0.660,0.002, 93.4,0.2, 2.62],
            [2050, 72, 0.626,0.002, 84.5,0.3, 2.58],
            [1850, 70, 0.605,0.002, 77.5,0.3, 2.53],
            [1350, 65, 0.529,0.002, 62.3,0.2, 2.44],
            [850, 61, 0.455,0.002, 44.2,0.1, 2.36]])
    heat_runs = [r_v_T_set(
            resistivity ={
                'r':dd[:,2]*1e-6,
                'dr':dd[:,3]*1e-6},
            pressure={'P':dd[:,1]},
            temperature={'T':dd[:,0]},
            fmt = 'v-',
            color = 'm',
            label = 'Pozzo 2022'
            )]
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Pozzo_2022_FeSi15(annotation_dict):
    dd = np.array([[103, 92, 144, 106, 106, 81, 79,76,72,67], # P
                [4350, 3350, 3000,3000,2500,2350,2200,1850,1350,850], # T 
                [0.928,0.93,0.883,0.916,0.917,0.946,0.947,0.951,0.965,0.967], # rho(uOhm m)
                [0.002]*10, # drho
                # [120.2,95,90.5,87.1,72.1,65.5,61.4,50,35.4,21.5], #k
                # [*[0.2]*5,[0.1]*5],#dk
                ]).T
    heat_runs = [r_v_T_set(
            resistivity ={
                'r':dd[:,2]*1e-6,
                'dr':dd[:,3]*1e-6},
            pressure={'P':dd[:,0]},
            temperature={'T':dd[:,1]},
            fmt = '^-',
            color = 'm',
            label = 'Pozzo 2022'
            )]
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Pozzo_2013_Fe_liquid(annotation_dict):
    # Table I
    ddd = np.array([# P, T, sigma, dsigma, k, dk
        # [339,6420,1.561,0.005, 248, 1],
        # [328,6350,1.56,0.005, 246,1],
        # [318,6282,1.544,0.005,243,1],
        [240,5700,1.48,0.005,212,1],
        [178,5200,1.410,0.005,183,1],
        [144,4837,1.355,0.005,165,1],
        [135,4700,1.360,0.005,159,1],
        [124,4630,1.338,0.005,154,1],
        ])
    heat_runs = []
    for dd in ddd:
        sigma = np.array(dd[2]*1e6)
        dsigma = np.array(dd[3]*1e6)
        r = np.array(1/sigma)
        # pdb.set_trace()
        heat_runs.append(r_v_T_set(
                resistivity ={
                    'r':[r],
                    'dr':[r/sigma*dsigma]},
                pressure={'P':[dd[0]]},
                temperature={'T':np.r_[dd[1]]},
                fmt = 'v',
                # color = 'm', # 2026-01-01
                color= "purple",
                # color = 'b',
                label = 'Pozzo 2013'
                ))
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Pozzo_2013_Fe_Si10_O08(annotation_dict):
    # Table II
    ddd = np.array([# P, T, sigma, dsigma, k, dk
        # [329,5700, 1.266,0.005, 160,1],
        # [295,5490, 1.238,0.005, 152,1],
        # [264,5280, 1.209,0.005, 143,1],
        [231,5050, 1.192,0.005, 135,1],
        [200,4810, 1.178,0.005, 126,1],
        [168,4550, 1.146,0.005, 117,1],
        [134,4260, 1.119,0.005, 107,1],
        ])
    heat_runs = []
    for dd in ddd:
        sigma = np.array(dd[2]*1e6)
        dsigma = np.array(dd[3]*1e6)
        r = np.array(1/sigma)
        heat_runs.append(r_v_T_set(
                resistivity ={
                    'r':[r],
                    'dr':[r/sigma*dsigma]},
                pressure={'P':[dd[0]]},
                temperature={'T':np.r_[dd[1]]},
                fmt = 'v-',
                # color = 'm',
                label = 'Pozzo 2013'
                ))
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Pozzo_2013_Fe_Si08_O13(annotation_dict):
    # Table III
    ddd = np.array([# P, T, sigma, dsigma, k, dk
        # [328,5500,1.243,0.005,148,1],
        # [296,5300,1.230,0.005,142,1],
        # [264,5095,1.210,0.005,134,1],
        [232,4870,1.118,0.005,126,1],
        [200,4640,1.157,0.005,118,1],
        [166,4385,1.134,0.005,109,1],
        [134,4112,1.105,0.005,99,1],
        ])
    heat_runs = []
    for dd in ddd:
        sigma = np.array(dd[2]*1e6)
        dsigma = np.array(dd[3]*1e6)
        r = np.array(1/sigma)
        heat_runs.append(r_v_T_set(
                resistivity ={
                    'r':[r],
                    'dr':[r/sigma*dsigma]},
                pressure={'P':[dd[0]]},
                temperature={'T':np.r_[dd[1]]},
                fmt = '^-',
                color = 'm',
                label = 'Pozzo 2013'
                ))
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Yin_2024(annotation_dict):
    # Table 1, only pressures including high T
    # Using R1
    ddd = [
        # P, T, sigma, dsigma, k_el, dk
        np.array([
           #R1 volume [100,300,6.52, 0.72, 115.19,7.85],
            [105, 300, 5.91, 0.66, 116.58, 6.62], #Using R2 volume
            [98.5,1562,37.86,2.79,105.32,7.37],
            [98.6,3521,70.01,3.33, 137.33,5.78],
        ]),
        np.array([
            #R1 volume [136,300,7.66,0.55, 85.57,4.78],
            [136,300,5.72,0.65, 128.56, 8.44], #R2 volume
            [132,2725,55.79,2.87,130.2,5.25],
            [134,4114,79.58,3.59,157.76,8.40],
            ])
        ]
    heat_runs = []
    for dd in ddd:
        heat_runs.append(r_v_T_set(
                resistivity ={
                    'r':dd[:,2]*1e-8,
                    'dr':dd[:,3]*1e-8},
                pressure={'P':dd[:,0]},
                temperature={'T':dd[:,1]},
                fmt = '-',
                lw = 3,
                # color = 'brown',
                # color='g', # 2026-01-01
                # color="greenyellow",
                # color="c",
                color=list(np.r_[227,130,255]/255),
                label = 'Yin 2024'
                ))
    add_to_plots(heat_runs,annotation_dict)
    return()


def add_Kleinschmidt_2023(annotation_dict):
    # Using their eqn 6
    TT = np.linspace(1850,6500,10) # Their full range of calcs for hcp
    TT = np.linspace(1850,4000,10) # A more reasonable plotting range
    EOS_info = EOS_table('Fe',print_log=False) 
    cc_fcc = np.r_[-2477,1434,0.933,-1228]
    cc_hcp_B = np.r_[17490,1136,1.684,-3760]
    cc_hcp_zz = np.r_[7464,1555,1.101,-2708]
    # for P in [30,70,160,300]:# eyeballed from Fig. 3
    cc_hcp = 2/3*cc_hcp_B+1/3*cc_hcp_zz
    dd_fcc = np.r_[-137.1, 35.29,0.02538, -20.7]
    dd_hcp_B = np.r_[373,24.35,0.05051,-82.2]
    dd_hcp_zz = np.r_[315.8,35.19,0.03958,-83.27]
    dd_hcp = 2/3*dd_hcp_B+1/3*dd_hcp_zz
    cc = cc_hcp
    dd = dd_hcp
    heat_runs = []
    for P_300K in [50,80,110,130]:# 150
        density_kg_m3 = interpolate.interp1d(EOS_info.pressure, 
            EOS_info.density_kg_m3, 
            kind='linear')(np.r_[P_300K])[0]
        sigma = 1/TT * (cc[0] + cc[1]*density_kg_m3*1e-3 + cc[2]*TT + cc[3]*np.log(TT))
        kk = dd[0] + dd[1]*density_kg_m3*1e-3 + dd[2]*TT + dd[3]*np.log(TT)
        heat_runs.append(r_v_T_set(
            resistivity ={'r':1e-6/sigma},
            thermal_conductivity = {'k':kk},
            pressure={'P_300K':P_300K},
            temperature={'T':TT},
            fmt = '-',
            color = 'm',
            label = 'Kleinschmidt 2023'
            ))
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_deKoker_2012(annotation_dict):
    Fe = {'rho_0R': 0.77, # uOhm m
        'rho_1R':0.084, # uOhm m
        'lambda_R':2.25, #W Ohm/ K^2 
        'a':0.77, 'b':1.29, 'c':-0.078, 'd':-0.057,
        'T_R': 3000, # K
        'V_R': 7.0, # cm3/mol atoms
        }
    EOS_info = EOS_table('Fe',print_log=False) 
    TT = np.linspace(3000,6350,100)

    def deKoker_BG(V,T):
        rho = Fe['rho_0R'] * (V/Fe['V_R']) ** Fe['a'] + Fe['rho_1R'] * (V/Fe['V_R'])**Fe['b'] * T/Fe['T_R']
        rho *= 1e-6 # Ohm m 
        return(rho)
    heat_runs = []
    P_300K_to_plot = [10,20,50,80,125,200]
    for P_300K in P_300K_to_plot:
        V2use = interpolate.interp1d(EOS_info.pressure, EOS_info.volume_per_fu, kind='linear')(P_300K)
        V2use *= 1e-24*6.022e23 #cm3/mol
        rho = deKoker_BG(V2use,TT)
        heat_runs.append(r_v_T_set(
            resistivity ={'r':rho},
            pressure={'P_300K':P_300K},
            temperature={'T':TT},
            fmt = '-',
            lw = 3,
            # color='k',# 2026-01-01
            color = 'c',
            label = 'de Koker 2012',
            ))
        if 1: #Option to add Wagle and Steinle-Neumann Thermodynamic calculation
            ## 
            T_melt = Komabayashi_2014_Tmelt([P_300K])[0]

            K_fcc = Komabayashi_2014_EOS('fcc')
            V_fcc = K_fcc
            K_hcp = Komabayashi_2014_EOS('hcp')
            ## TOUGH TO BE SELF-CONSISTENT!!
            # P_melt = calc_P_total(P_300K,T_melt) 
            P_melt = P_300K + 20 
            K_sol = [K_fcc if P_melt < 80 else K_hcp][0]
            K_liq = Komabayashi_2014_EOS('liquid')
            Ziman_ratio = 1
            # Eqn 4 of Wagle and Steinle-Neumann
            # ratio = beta_liq/beta_sol (density_liq/density_sol)**-2
            #       = K_sol/K_liq  ( V_sol/V_liq)**-2
            #       = (K sol V_sol**-2) / (K_liq V_liq**-2)
            for sign, EE in zip([1,-1],[K_sol,K_liq]):
                VV = np.linspace(EE.V0*1.3, EE.V0*0.5, 500) #A^3/unit cell
                PP = total_pressure(EE,VV,T_melt)
                V_melt = interpolate.interp1d(PP,VV)([P_melt])[0]
                V = V_melt
                T = T_melt
                dV = V*0.01
                dP = total_pressure(EE,V+dV,T) - total_pressure(EE,V,T)
                K_T = -V/dV * dP
                Ziman_ratio *= (K_T * V**-2)**sign
                print('K_T',K_T)
                print('V',V)
            print('Ziman ratio:', Ziman_ratio)
            rho_liq = deKoker_BG(V2use,T_melt)
            rho_sol = rho_liq/Ziman_ratio
            heat_runs.append(r_v_T_set(
                resistivity = {'r':[rho_sol,rho_liq]},
                pressure = {'P':[P_melt]*2},
                temperature={'T':np.array([T_melt]*2)},
                fmt = '*',
                color='k',
                label = 'Wagle 2018'))
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Bi_2002(annotation_dict):
    Bi_2002 = [{'rho':0.689655, 'P':101.1, 'T':2010}, # From Bi paper
        {'rho': 1.52207,'P':146.7, 'T': 3350}, # Measured carefully from Xu 2018 plot
        {'rho':1.30719, 'P': 208.0,'T':5220}] # From Bi paper

    sss = [Bi_2002,'r','s']
    ss = sss[0]
    color = sss[1]
    fmt = sss[2]
    heat_runs = []
    for datum in ss:
        resistivity = {'r':[datum['rho']*1e-6]}
        if 'drho' in datum:
            resistivity['dr'] = [datum['drho']*1e-6]
        heat_runs.append(r_v_T_set(
            resistivity = resistivity,
            pressure={'P':datum['P']},
            temperature={'T':datum['T']},
            fmt = fmt,
            color = color,
            label = 'Bi 2002',
            ))
    add_to_plots(heat_runs,annotation_dict)
    return()
def add_BerradaSeccoReview(annotation_dict):
    #From Table 1
    Gardiner_Stacey_1971 =  [
        {'rho':0.25,'P':135,'T':2500,'phase':'liquid'},
        {'rho':0.69, 'P':330, 'T': 5500,'phase':'liquid'}
        ]
    # Keeler_Royce_1971 = [{'rho':0.67, 'P':140, 'T':'shock'}] # From Berrada review
    Keeler_Royce_1971 = [{'rho':0.666, 'drho':0.067,'P':140, 'T':2752}] # By hand EZ robust DataTheif from deKoker 2012

    Stacey_Anderson_2001 = [{'rho':1.22, 'P':135,'T':3750},
                {'rho':1.12, 'P':330, 'T':4971}]
    Stacey_Loper_2007 = [{'rho':3.62,'P':135,'T':3739},
                {'rho':4.65,'P':330,'T':5000}]
    # Davies_2007 = [{'rho':(1.25+1.9)/2,'drho':(1.9-1.25)/2, 'P': 135, 'T':4023}]
    Pozzo_2013 = [{'rho':0.747,'P':124,'T':4630,'phase':'liquid'},
                {'rho':0.64,'P':328,'T':6350,'phase':'liquid'}]
    Ohta_2016 = [{'rho':0.404,'P':140,'T':3750}]
    Konopkova_2016 = [{'rho':3.7,'drho':1.5,'P':130,'T':3000,'phase':'solid'}]
    Xu_2018 = [{'rho':1.008,'P':136,'T':4000,'phase':'solid'},
                {'rho':0.998, 'P':330,'T':6000,'phase':'solid'}]
    # Wagle_2019 = [{'rho':0.67,'drho':0.27,'P':130,'T':''}]
    Zhang_2020  = [{'rho':0.8,'drho':0.05,'P':136,'T':4000,'phase':'solid'}]

    studies2use = [
        [Gardiner_Stacey_1971,'m','s'],
        [Keeler_Royce_1971,'b','o'],
        [Stacey_Anderson_2001,'y','d'],
        [Stacey_Loper_2007,'y','s'],
        # [Davies_2007,'m','*'],
        [Pozzo_2013,'m','*'],
        [Ohta_2016,'b','*'],
        [Konopkova_2016,'m','*'],
        [Xu_2018,'y','*'],
        [Zhang_2020,'g','^'],
        ]

    for sss in studies2use:
        ss = sss[0]
        color = sss[1]
        fmt = sss[2]
        heat_runs = []
        for datum in ss:
            resistivity = {'r':[datum['rho']*1e-6]}
            if 'drho' in datum:
                resistivity['dr'] = [datum['drho']*1e-6]
            heat_runs.append(r_v_T_set(
                resistivity = resistivity,
                pressure={'P':datum['P']},
                temperature={'T':datum['T']},
                fmt = fmt,
                color = color,
                label = 'Berrada review'
                ))
        add_to_plots(heat_runs,annotation_dict)
    return()


def add_Kraus2022(annotation_dict):
    datasets = annotation_dict["datasets"]
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    plt.figure(allFigs["PMTvsE"]["CpT"].figN) 
    # Reinterpreting Yoo
    #we find a heat capacity of 4.2(1.0) kb/atom following [56] and a shock temperature of 5530(530) K at 260 GPa,
    plt.errorbar(5530, 4.2*8.31,xerr=530,yerr=1.0*8.31,fmt='r-',label='Yoo via Kraus 2022')
    return()

def add_to_legend(annotation_dict,allFigs,legend_info):
    if len(legend_info["Pmax_plotted"]):
        plt.figure(allFigs["PMTvsE"]["legend"].figN)
        label = legend_info["label"]
        phase = ["liquid" if label in ["Ohta 2023", "Pozzo 2013","de Koker 2012"] else "hcp"][0]
        type = ["theory" if label in ["Pozzo 2013", "Pozzo 2016", "de Koker 2012", "Yin 2024"] else "exp."][0]
        if annotation_dict["include phase in label"]:
            label = '%s (%s %s)' % (label, phase, type)
        if annotation_dict["include pressures in label"]:
            label = '%s \n %s GPa' % (label, ", ".join([str(int(np.round(P))) for P in legend_info["Pmax_plotted"]])) 

        if not("ms" in legend_info):
            legend_info["ms"] = None
        plt.plot(legend_info["x"],
            legend_info["y"],
            legend_info["fmt"],
            color=legend_info["color"],
            ms = legend_info["ms"],
            alpha = 1,
            lw = legend_info["lw"],
            label=label)  
    return()  

def add_Konopkova(annotation_dict):
    datasets = annotation_dict["datasets"]
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    Konopkova_text = np.array([
        [40,2350,150,35,10]
        ])
    Konopkova_eyeballing = np.array([
        [60, 2200, 700, 32, 8],
        [73,2300,700,20,12],
        [85, 2000, 500 , 50,10],
        [110, 2500, 700 , 40,20],
        [132, 2500, 800, 45,10]
        ])
    KK = np.r_[Konopkova_text,Konopkova_eyeballing]
    heat_runs = []
    for i,P in enumerate(KK[:,0]):
        heat_runs.append(r_v_T_set(
            resistivity = {
                'r':[0],
                # 'dr':[0]
                },
            pressure={
                # 'P_300K':P
                'P':[P],
                },
            temperature={
                'T':KK[i,1:2],
                'dT':KK[i,2:3]},
            thermal_conductivity = {"k":KK[i,3:4],
               "dk": KK[i,4:5]},
               # "dk-":dd["dk"]},
            fmt = '*',
            # color="m", # 2026-01-01
            color="green",
            label = 'Konopkova 2016',
            ))
    add_to_plots(heat_runs,annotation_dict,plot_r_Boolean=False)

    folder = datasets[-1].fileI.folder
    name2save = '%sPMTvsElectricalTk_annotated.pdf' %(datasets[-1].fileI.fnameSequence)
    plt.savefig(folder+name2save,bbox_inches = "tight",transparent = False)
    print('Saved',name2save)
        # {'P':73,'T':2300,'dT':700,'k':20,'dk':12},
    return()

def add_Andrault_2025(annotation_dict):
    datasets = annotation_dict["datasets"]
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    rrr = Andrault_2025_data()
    heat_runs = []
    for rr in rrr:
        P = rr["P_avg"]
        k = rr["TPK"][:,2]
        T = rr["TPK"][:,0]
        heat_runs.append(r_v_T_set(
            resistivity = {
                'r':np.zeros_like(T),
                # 'dr':[0]
                },
            pressure={
                # 'P_300K':P,
                'P':P*np.ones_like(T),
                },
            temperature={
                'T':T},
            thermal_conductivity = {"k":k},
               # "dk": dd["dk"]},
               # "dk-":dd["dk"]},
            fmt = '-',
            # ms = 4,
            # color="y", # 2026-01-01
            color='b',
            lw = 3,
            label = 'Andrault 2025',
            ))

            #     heat_runs.append(r_v_T_set(
            # resistivity ={'r':rho},
            # pressure={'P_300K':P_300K},
            # temperature={'T':TT},
            # fmt = '-',
            # color = 'g',
            # label = 'de Koker 2012',
            # ))
    add_to_plots(heat_runs,annotation_dict,plot_r_Boolean=False)

    folder = datasets[-1].fileI.folder
    name2save = '%sPMTvsElectricalTk_annotated.pdf' %(datasets[-1].fileI.fnameSequence)
    plt.savefig(folder+name2save,bbox_inches = "tight",transparent = False)
    print('Saved',name2save)
    # Pmax_plotted = []
    # for rr in rrr:
    #     P = rr["P_avg"]
    #     mm = '-'
    #     if P >= pressure_range[0] and P <= pressure_range[1]:
    #         if color_scheme:
    #             color = color_by_pressure(annotation_dict,P)
    #         else:
    #             color = 'y'
    #         plt.figure(allFigs["PMTvsE"]["Tk"].figN)
    #         k = rr["TPK"][:,2]
    #         T = rr["TPK"][:,0]
    #         plt.plot(T,k,mm,color=color,alpha = alpha)
    #         Pmax_plotted.append(P)
    # add_to_legend(annotation_dict,allFigs,
    #     {"x":T,"y":k,
    #     "Pmax_plotted":Pmax_plotted,
    #     "label":label,
    #     "fmt":mm,
    #     "color":color})

    return()

def add_Hasegawa2024(annotation_dict):
    datasets = annotation_dict["datasets"]
    allFigs = annotation_dict["allFigs"]
    pressure_range = annotation_dict["pressure_range"]
    alpha = annotation_dict["alpha"]
    color_scheme = annotation_dict["color_scheme"]
    ddd = Hasegawa_2024()
    heat_runs = []
    for i,dd in enumerate(ddd):
        # P = dd["P"][0]
        heat_runs.append(r_v_T_set(
            resistivity = {
                'r':np.zeros_like(dd["T"]),
                # 'dr':[0]
                },
            pressure={
                # 'P_300K':P
                'P':dd["P"],
                },
            temperature={
                'T':dd["T"],
                'dT':dd["dT"]},
            thermal_conductivity = {"k":dd["k"],
               "dk": dd["dk"]},
               # "dk-":dd["dk"]},
            fmt = '^',
            # ms = 4,
            # color="orange", # 2026-01-01
            color = 'greenyellow',
            # color = "purple",
            # color = "teal",
            # color = "m",
            # color = list(np.r_[227,130,255]/255),
            label = 'Hasegawa 2024',
            ))
    add_to_plots(heat_runs,annotation_dict,plot_r_Boolean=False)
    
    folder = datasets[-1].fileI.folder
    name2save = '%sPMTvsElectricalTk_annotated.pdf' %(datasets[-1].fileI.fnameSequence)
    plt.savefig(folder+name2save,bbox_inches = "tight",transparent = False)
    print('Saved',name2save)

def add_Yong2019_Silber2018(annotation_dict):
    labels = ['Silber 2018', 'Yong 2019']
    for ii, ddd in enumerate([load_Silber_2018_by_eye(),load_Yong_2019()]):
        heat_runs = []
        for data in ddd:
            P = data[0]
            T_rho = np.array(data[1])
            TT = T_rho[:,0]
            rho = T_rho[:,1]*1e-8
            heat_runs.append(r_v_T_set(
                resistivity = {
                    'r':rho},
                pressure={
                    'P_300K':P},
                temperature={
                    'T':TT},
                fmt = '.',
                label = labels[ii]
                ))
        add_to_plots(heat_runs,annotation_dict)
    return()

def add_Zhang_2020(annotation_dict):
    # Note: EYEBALLED Notes are in Zhang_data.py
    P_and_data = Zhang_2020_PRL()
    heat_runs = []
    for Pdd in P_and_data:
        P = Pdd[0]
        dd = np.array(Pdd[1])
        heat_runs.append(r_v_T_set(
            resistivity = {
                'r':dd[:,2]*1e-8,
                'dr':dd[:,3]*1e-8},
            pressure={
                'P_300K':P},
            temperature={
                'T':dd[:,0],
                'dT':dd[:,1]},
            fmt = 's',
            ms = 4,
            # color='c', # 2026-01-01
            # color = 'y',
            color="black",
            # color='b',
            # color='teal',
            label = 'Zhang 2020',
            ))
    add_to_plots(heat_runs,annotation_dict)
    return()

def add_Ohta_2023_data(annotation_dict):
    color = 'k' # 2026-01-01
    # color = "teal"

    # Table S3
    PP = [[40,3], [36,3], [38,3], [35,3], [49,2], [65,5], [70,6], [79,5], [105,4,-6], [135,+6,-9]]
    for P in PP:
        if len(P) == 2:
            P.append(-P[1])
    TT = [[2460,180], [2570,150], [2510,140], [2710,170], [2754], [3033], [3100,190], [3114], [3432], [3963]]
    for T in TT:
        if len(T) == 1:
            T.append(0)
    rho = [[124,+16,-21], #run 1
            [117,+15,-20],# 2
            [123,+16,-21], # 2
            [129,+17,-22], # 2
            [91,+9,-13], # CORRECTED, run 9
            [81,+9,-11], # CORRECTED, run 6
            [76,+10,-13], # 3
            [68,+7,-10], # CORRECTED 7
            [75,+9,-13], #CORRECTED 4 
            [66,+9,-12]] # CORRECTED 5
    corrected = [0,0,0,0,True,True,0,True,True,True]
    use_corrected = False

    encapsulated_runs = []
    for i in np.r_[0:len(PP)]:
        if use_corrected or not(corrected[i]):
            encapsulated_runs.append(r_v_T_set(
            resistivity = {
                'r':[rho[i][0]*1e-8],
                'dr+':[rho[i][1]*1e-8],
                'dr-':[-rho[i][2]*1e-8]},
            pressure={
                'P':[PP[i][0]],
                'dP':[PP[i][1]],},
            temperature={
                'T':np.r_[TT[i][0]],
                'dT':np.r_[TT[i][1]]},
            fmt = 'v',
            color=color,
            label = 'Ohta 2023',
            ))

    # Table S2 
    ## P_300K, duration (ms), P_hot, T_hot, RbyR Gomi, P_hot, resistivity 
    TS2 = [[[61.4, 7.2, -6.7], 3, [104.7,3.6,-5.9], [5200, 460], 11.03, [82.9, 9.9, -14.1]],
          # P is too low!! [[18.8, 0.4, -0.5], 1, [41.8,4.0,-4.4], [6320, 540], 6.84, [130.6, 11.8, -11.8]],
          [[40.3, 5.6, -5.2], 3, [65.0, 4.9, -5.1], [5430, 550], 8.78, [94.4, 10.4, -13.2]],
          [[51.2, 6.5, -6.1], 3, [78.8, 4.9, -5.1], [5060, 480], 8.20, [75.8, 9.9,-13.6]],
          [[74.0, 5.3, -5.0], 6, [135.1, 6.4, -9.1], [6680, 950], 11.46, [75.8, 9.9, -13.6]],
          [[31.9, 1.4, -1.4], 1, [48.7, 2.4, -2.4], [4860, 110], 8.13, [104.6, 10.5, -14.6]]
          ]

    instantaneous_heat_runs = []
    for row in TS2:
        instantaneous_heat_runs.append(r_v_T_set(
            resistivity = {
                'r':[row[5][0]*1e-8],
                'dr+':[row[5][1]*1e-8],
                'dr-':[-row[5][2]*1e-8]},
            pressure={
                'P':[row[2][0]],
                'dP+':[row[2][1]],
                'dP-':[-row[2][2]]},
            temperature={
                'T':np.r_[row[3][0]],
                'dT':np.r_[row[3][1]]},
            fmt = 'v',
            color=color,
            label = 'Ohta 2023'
            ))

    add_to_plots(encapsulated_runs,annotation_dict)
    add_to_plots(instantaneous_heat_runs,annotation_dict)
    return()

def add_Ohta_2025_data(annotation_dict):
    color = 'k'
    aaa = Ohta_2025_Fe_12Ni_13Si()
    r2plot = []
    for aa in aaa:
        r2plot.append(r_v_T_set(
            resistivity = aa["resistivity"],
            pressure = aa["pressure"],
            temperature = aa["temperature"],
            color=color,label="Ohta 2025"))
    add_to_plots(r2plot,annotation_dict)
    return()

def add_Ohta2016_Suehiro2019_data(annotation_dict):
    Ohta_2016_runs = []
    for P_Ohta in Ohta_2016_data():
        P = P_Ohta[0]
        Ohta = P_Ohta[1]
        Ohta_2016_runs.append(r_v_T_set(
            resistivity = {
                'r':Ohta[:,2]*1e-8,
                'dr+':Ohta[:,3]*1e-8,
                'dr-':Ohta[:,4]*1e-8},
            pressure={'P_300K':P},
            temperature={
                'T':Ohta[:,0],
                'dT':Ohta[:,1]},
            fmt = '.',
            label = 'Ohta 2016'
            ))

    for P_Ohta in Ohta_2016_external_heater():
        P = P_Ohta[0]
        rho = P_Ohta[1][:,1]*1e-8
        T = P_Ohta[1][:,0]
        if 1: #extrapolate to 1000 K
            poly = np.polyfit(T,rho,1)
            rho = np.r_[rho,np.polyval(poly,1000)]
            T = np.r_[T,1000]
        Ohta_2016_runs.append(r_v_T_set(
            resistivity = {
                'r':rho},
            pressure={'P_300K':P},
            temperature={
                'T':T},
            fmt = '--',
            ))

    PP,TT,rho_mid_max_min,VbyV0 = Suehiro_2019_data()
    #Note paper says "Thermal pressure is not taken into account here (Figure 2)."
    Suehiro_runs = []
    for i in np.r_[0:len(PP)]:
        rmm = np.array(rho_mid_max_min[i])
        Suehiro_runs.append(r_v_T_set(
            resistivity = {
                'r':rmm[:,0]*1e-8,
                'dr+':(rmm[:,1]-rmm[:,0])*1e-8,
                'dr-':(rmm[:,0]-rmm[:,2])*1e-8},
            pressure={
                'P_300K':np.array(PP[i])[:,0],
                'dP':np.array(PP[i])[:,1]},
            temperature={
                'T':np.array(TT[i])[:,0],
                'dT':np.array(TT[i])[:,1]},
            fmt = '.',
            label = 'Suehiro 2019',
            # color='royalblue',
            # color='indigo', # 2026-01-01
            # color = 'greenyellow',
            color = 'c',
            ))

    add_to_plots(Ohta_2016_runs,annotation_dict)
    add_to_plots(Suehiro_runs,annotation_dict)

    return()

