'''
Add simulation results
'''
import numpy as np
import matplotlib.pyplot as plt
from dataclasses import dataclass
import json
from scipy.interpolate import interp1d 
import pdb

from ._plot_processed_data import color_by_pressure, annotate_and_clean

@dataclass
class constants_from_nate:
    speed_of_light: float = 299792458.0  # meters per second (default value)
    boltzmann_constant: float = 1.380649e-23  # joules per kelvin (default value)
    R: float = 8.31446261815324  # Gas constant
    eps: float = 0.05  # Smoothing parameter in enthalpy formulation
    # self.h = 6.62607015e-34  # Planck's constant
    # self.c = 299792458.0  # speed of light
    # self.kb = 1.380649e-23  # Boltzmann constant
    # self.qe = 1.60217663e-19  # Charge of electron
    lorenz: float = np.pi**2/3.0 * (1.380649e-23 / 1.60217663e-19)**2

def generate_cv(part_data, T):
    if "Debye_T" in part_data:
        debye_T = part_data["Debye_T"]
        Tx = np.linspace(300.0, 6000.0, 100)
        def integrand(x):
            return x**4 * np.exp(x) / (np.exp(x)-1)**2
        integral = np.fromiter(
            map(lambda b: scipy_int_quad(integrand, 0.0, debye_T/b)[0], Tx),
            dtype=np.double)
        def curve(x, a, b, c, d):
            return a + b / (c * x ** d)
        Df = 3 * (Tx / debye_T) ** 3 * integral
        cv = 3 * constants_from_nate().R / part_data["atomic_mass"] * Df
        coeffs, pcov = curve_fit(curve, Tx, cv)
        return(curve(T, *coeffs))
    elif 'cv_mol' in part_data:
        return(eval(part_data['cv_mol'], {'R':constants_from_nate().R ,'T':T})/part_data["atomic_mass"]) #J/kg/K  
    else:
        return(eval(part_data['cv'], {'T':T})) #J/kg/K

def evaluate_L_mol(part_data):
    return(part_data["delta_S"] * 
         part_data["Tm"]   # K 
         )# J/mol

def evaluate_L(part_data):
    return(evaluate_L_mol(part_data)/part_data["atomic_mass"]) # J/kg

def make_h_sigma_lookup(part_data): # Adapted from Nate's code in _simulation.py
    TT = np.linspace(300, 7000, 700)
    part_data["T for lookup"] = TT
    if isinstance(part_data["sigma"],str):
        # print(part_data["sigma"])
        sigma_sol = np.array([eval(part_data["sigma"],{'T': T}) for T in TT])
        delta_sigma = (part_data["sigma_liq_by_sol"]-1) * eval(part_data["sigma"],{'T':part_data["Tm"]})
        part_data["sigma lookup (S/m)"] = sigma_sol + delta_sigma/ 2 * (1 + np.tanh(constants_from_nate().eps * (TT - part_data["Tm"])))
    if part_data["name"] == "Fe":
        cv = generate_cv(part_data, TT)
        L = evaluate_L(part_data)
        delta_h = np.array([np.trapz(cv[:i], TT[:i]) for i in np.r_[0:len(TT)]])  # J/kg 
        # delta_h = cv * (TT - 300) 
        delta_h += L / 2 * (1 + np.tanh(constants_from_nate().eps * (TT - part_data["Tm"])))
        part_data["cv lookup (J/kg/K)"] = cv 
        part_data["enthalpy lookup (J/kg)"] = delta_h
    if 0:
        plt.figure(); plt.plot(TT,delta_h); plt.show(); pdb.set_trace()
        plt.figure(); plt.plot(TT,1/part_data["sigma lookup (S/m)"]); plt.show()
    if 1:#part_data["name"] == "Fe":
        part_data['k lookup (W/m/K)'] = np.array([eval(part_data["k"],{'T': T, 'lorenz':2.44e-8}) for T in TT])
        print("WARNING: missing delta k jump...which I think is in dac-mod-zack")
    return(part_data)

def load_json(folder,filename,n_generations = 1, separator='..'):
    with open(folder+filename) as f:
        data = json.load(f)
    if n_generations == 1:
        return(data)
    elif n_generations == 2:
        parent_list = []
        families = []
        for key,val in data.items():
            parent,child = key.split(separator) 
            if not(parent in parent_list):
                families.append({'name': parent}) # start a new dictionary in the list of dictionaries 
                parent_list.append(parent)
            ii = parent_list.index(parent)
            families[ii][child] = val # add an element to the newest dictionary in the list
    else:
        raise Exception('n_generations = 1 or 2')
    return(families)

def add_simulations(sim_list,allFigs,processingOptions):
    allFigs["PMTvsE"] =  allFigs["PMTvsE"]
    if 1:
        plt.figure(allFigs["PMTvsE"]["Trho"].figN)
        ax0 = allFigs["PMTvsE"]["Trho"].axes[0]       
        plt.ylabel('Resistivity ($\mu\Omega$ cm)')
        plt.xlabel('Temperature (K)')
        plt.ylim(processingOptions.PMTvsE.rho_limits_vs_temperature)
        plt.xlim(processingOptions.PMTvsE.Tlimits4plot)

        plt.figure(allFigs["PMTvsE"]["Tk"].figN)
        ax0 = allFigs["PMTvsE"]["Tk"].axes[0]
        plt.ylabel('$k$, $LT/r$ (W/m/K)')
        plt.xlabel('Temperature (K)')
        plt.ylim(processingOptions.PMTvsE.k_limits_vs_temperature)
        plt.xlim(processingOptions.PMTvsE.Tlimits4plot)

        plt.figure(allFigs["PMTvsE"]["Th"].figN)
        ax0 = allFigs["PMTvsE"]["Th"].axes[0]
        plt.ylabel('Enthalpy (kJ/mol)')
        plt.xlabel('Temperature (K)')
        plt.xlim(processingOptions.PMTvsE.Tlimits4plot)

        plt.figure(allFigs["PMTvsE"]["CpT"].figN)
        ax0 = allFigs["PMTvsE"]["CpT"].axes[0]
        plt.ylabel('Cv (J/mol/K)')
        plt.xlabel('Temperature (K)')
        plt.ylim(processingOptions.PMTvsE.CmaxLimits)
        plt.xlim(processingOptions.PMTvsE.Tlimits4plot)

        plt.figure(allFigs["PMT"]["P-T_path"].figN)
        ax0 = allFigs["PMT"]["P-T_path"].axes[0]
        plt.ylabel('Temperature (K)')
        plt.xlabel('Pressure (GPa)')

    sim_folder = '/Users/zgeballe/Documents/FE-modeling/outputs/dac/'
    for ff in sim_list:
        f1 = ff+'_metadata.json'
        f2 = ff+'_lineouts.json'
        print(f'Loading {f1}...')
        metadata = load_json(sim_folder,f1)
        lineouts = load_json(sim_folder, f2, n_generations = 2)
        mat_dict = metadata["yaml_dict"]
        mat_props_lookups  = {}
        for i, mat_name in enumerate(['Fe','ruby','KCl']):
            m2add = [pp for pp in mat_dict['materials'] if pp['name'] == mat_name][0]
            make_h_sigma_lookup(m2add)
            mat_props_lookups[mat_name] = m2add

        h_lookup = mat_props_lookups["Fe"]["enthalpy lookup (J/kg)"]*mat_props_lookups["Fe"]["atomic_mass"]
        cv_lookup = mat_props_lookups["Fe"]["cv lookup (J/kg/K)"]*mat_props_lookups["Fe"]["atomic_mass"]
        T_lookup = mat_props_lookups["Fe"]['T for lookup']
        f_sigma = interp1d(T_lookup,mat_props_lookups["Fe"]["sigma lookup (S/m)"])
        f_enthalpy = interp1d(T_lookup,h_lookup)
        f_cv = interp1d(T_lookup,cv_lookup)
        # f_h_total_Joules = interp1d(mat_props_lookups["Fe"]['T for lookup'],h_total_Joules)
        # latent_heat_mol = evaluate_L_mol(mat_props_lookups["Fe"])# J/mol
        fcc_onset_T_dT = [None,None]
        T_plateau = None
        if "pressure_300K" in metadata['yaml_extras']:
            P_300K = metadata['yaml_extras']["pressure_300K"]
            P_th = 0
        elif "sample" in metadata['yaml_extras']:
            P_300K = metadata['yaml_extras']["sample"]["pressure"]["300K"]
            P_th =  metadata['yaml_extras']["sample"]["pressure"]["thermal"]
            if "phase" in metadata["yaml_extras"]["sample"]:
                T_plateau = metadata["yaml_extras"]["sample"]["T_plateau"]
                if "fcc_onset" in metadata["yaml_extras"]["sample"]["phase"]:
                    ph = metadata["yaml_extras"]["sample"]["phase"]["fcc_onset"]
                    fcc_onset_T_dT = [ph["T"],ph["dT"]]
        else:
            for P in [50,60,70,80,116,125]:
                search_term = "_P%i" % P
                if search_term in metadata["yaml_dict"]["mesh_file"]:
                    P_300K = P 
        color = color_by_pressure(processingOptions,P_300K)

        T0 = 300
        if "Tmelt" in metadata["processed_results"]:
            Tmelt = metadata["processed_results"]["Tmelt"]
        else:
            Tmelt = None
        T_fcc_onset = None
        if "sample" in metadata["yaml_extras"] and "phase" in metadata["yaml_extras"]["sample"]:
            ph = metadata["yaml_extras"]["sample"]["phase"]
            if "fcc_onset" in ph:
                T_fcc_onset = ph["fcc_onset"]["T"]


        if T_plateau == None:
            T_plateau = Tmelt # Use simulation's Tmelt for old simulations without T_plateau

        # if Tmelt == None:
        #     Tmelt = T_plateau

        if T_plateau == None and Tmelt == None:
            raise Exception('T_plateau and Tmelt cannot both be None')

        for ll in lineouts:
            vv = np.array(ll["value"])
            if "Apparent T" and "w/o" in ll["name"]:
                if "top" in ll["name"]:
                    T_top = vv
                    time = np.array(ll["time"])*1e-6
                if "bottom" in ll["name"]:
                    T_bot = vv
            if "4 point voltage" in ll["name"]:
                V4p = vv
            if "Current" in ll["name"]:
                current = vv

        max_T_model = 300
        for i_prop, prop_base in enumerate(['Fe_resistivity','Fe_enthalpy']):
            # key = prop_base + '..lab_data_temperature_range'
            key = 'lab_data_temperature_range'
            if not(key in metadata['yaml_extras']):
                metadata['yaml_extras'][key] = [2000,4800]
            else:
                print(f'{prop_base} data range:')
                print(metadata['yaml_extras'][key])
            max_T_model = max(max_T_model,metadata['yaml_extras'][key][1])
            T1,T2 = metadata['yaml_extras'][key]
            T2 = np.min(np.r_[T2,np.max(np.r_[T_top,T_bot])])
            def plot_val_and_Tm(TT, val):
                plt.plot(TT,val,ls=ls,color=color)
                for T_trans, symbol in zip([Tmelt,T_fcc_onset],['o','^']):
                    if T_trans != None and T_trans <= max(TT) and T_trans > min(TT):
                        plt.plot(T_trans,interp1d(TT,val)(T_trans),symbol,ms=5,color=color)
                return()
            for i_min, minT in enumerate([T0,T1]):
                maxT = [T1,T2][i_min] 
                ls = [':','-'][i_min]
                TT = np.linspace(minT,maxT,100)
                if i_prop == 0:
                    rr = 1/f_sigma(TT)
                    plt.figure(allFigs["PMTvsE"]["Trho"].figN)
                    plot_val_and_Tm(TT,rr*1e8)

                    plt.figure(allFigs["PMTvsE"]["Tk"].figN)
                    #'lorenz * T * %.8e * %s' % (yaml_extras["relative_Lorenz"], mat["sigma"])
                    kk = 2.44e-8 * TT / rr
                    plt.plot(TT,kk,ls=ls,color=color)
                    plot_val_and_Tm(TT,kk)
                else:
                    plt.figure(allFigs["PMTvsE"]["Th"].figN)
                    plt.plot(TT,f_enthalpy(TT)*1e-3,ls=ls,color=color)
                    plt.figure(allFigs["PMTvsE"]["CpT"].figN)
                    plot_val_and_Tm(TT,f_cv(TT))

        plt.figure(allFigs["PMT"]["P-T_path"].figN)
        PT_path = interp1d([300,T_plateau],P_300K+np.r_[0,P_th],fill_value='extrapolate')
        TT = [300,max_T_model]
        plt.plot(PT_path(TT),TT,'-',color=color)
        if "TheRhombus" in ff and "61GPa" in ff: # Mark as decompression
            mfc = "w"
        else:
            mfc = None
        if not(None in fcc_onset_T_dT):
            plt.errorbar(PT_path(fcc_onset_T_dT[0]),fcc_onset_T_dT[0],yerr=fcc_onset_T_dT[1],fmt='*',mfc = mfc,ms = 10, color=color)
        if not(Tmelt == None):
            plt.plot(PT_path([Tmelt]), Tmelt,'o',mfc = mfc,color=color)

        if 1:#all([p in locals().keys() for p in ["T_top","T_bot","V4p","current"]]):
            R4p = V4p/current
            Tavg = np.mean(np.c_[T_bot,T_top],axis=1)
            # R4p = [V/I if I > 1e-5 else -1e-5 for V, I in zip(info2return['V4p_lineout']['value'],II)]
            # ii4R = [i for i, R in enumerate(R4p) if R > 0 and i in ii4T]
            i2plot = [i for i,T in enumerate(Tavg) if (time[i]>0 and time[i] < metadata["yaml_extras"]["pulse_duration"])]
            # pdb.set_trace()
            plt.figure(allFigs["PMTvsE"]["TR"].figN)
            plt.plot(Tavg[i2plot],R4p[i2plot],':',color=color)

            # plt.figure(allFigs["PMTvsE"]["Th"].figN)
            # ax0 = allFigs["PMTvsE"]["Th"].axes[0]

            # plt.plot(Tavg[i2plot],np.array(dd.TvE["h4TE"])*1e-6,'-',color=dd.color2plot)
    annotate_and_clean(processingOptions,allFigs)
    return()

