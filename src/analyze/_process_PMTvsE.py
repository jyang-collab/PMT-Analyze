"""
Created on Mon Nov  1 16:40:58 2021

@author: Zack Geballe

The main processing code for combining PMT temperature and electrical data 
- R(T)
- r(T)
- p(T)
- E(T)
- Cp(T)
- Latent heat
""" 

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Polygon
from matplotlib import patches
from scipy import interpolate
from scipy import signal

from ._process_functions_general import filter_timeseries
from ._process_PMT_functions import *

# class sample_props:
#     def __init__(self,length, width, thickness, VbyV0, rho0, molar_mass):
#         self.length = length
#         self.width = width 
#         self.thickness = thickness
#         rho = rho0/VbyV0 #kg/m3
#         self.rho = rho
#         self.mass = rho*length*width*thickness
#         self.molar_mass = molar_mass


def time_overlap(tprimary,tsecondary):
    tstart = np.max([np.min(tprimary),np.min(tsecondary)])
    tend = np.min([np.max(tprimary),np.max(tsecondary)])
    i = np.where((tprimary>tstart) & (tprimary<tend))
    t = tprimary[i]
    return(i,t)


def plot_PMTvsE(dataSet,pOpts,PMTvsE_gsFigs):

    # PMTvE = calculate_PMTvE(dataSet,pOpts)
    #interpolate V and R vs. t_streak
    #f4VT = interpolate.interp1d(t4V,V,fill_value='quartic')
    #V4t_T = f4VT(t4T)
    t4R = dataSet.Electrical.ttf
    RR = dataSet.Electrical.RRf
    
    power = dataSet.Electrical.ppf
    energy = dataSet.Electrical.eef 
    t4V = dataSet.Electrical.time

    # Find union of Right and Left PMT (or one if the other was not processed)
    t0 = []
    t1 = []
    dt = []
    BBB = [dataSet.LeftPMTBoolean,dataSet.RightPMTBoolean]
    PPP = [dataSet.LeftPMT,dataSet.RightPMT]
    for BB,PP in zip(BBB,PPP):
        if BB:
            t0.append(np.min(PP.tt_f))
            t1.append(np.max(PP.tt_f))
            dt.append(PP.tt_f[1]-PP.tt_f[0])
    a = np.max(t0)
    b = np.min(t1)
    N = int(np.ceil((b-a)/np.min(dt)))
    t4T = np.linspace(a,b,N)
    TTT = []
    for BB, PP in zip(BBB,PPP):
        if BB:
            ff = interpolate.interp1d(PP.tt_f,PP.T1color_f) 
            TTT.append(ff(t4T))
    TT = np.mean(TTT, axis = 0)
    dT = np.std(TTT, axis = 0)
    
    f4R_PMT = interpolate.interp1d(t4R,RR,fill_value='quartic')
    f4E_PMT = interpolate.interp1d(t4V,energy,fill_value='quartic')
    f4Telectrical = interpolate.interp1d(t4T,TT,fill_value='quartic')
    iTR,t4TR = time_overlap(t4T,t4R)
    iRT,t4RT = time_overlap(t4R,t4T)
    R4TR = f4R_PMT(t4TR)
    T4TR = TT[iTR]
    E4TE = f4E_PMT(t4TR)
    T4TE = TT[iTR]
    R4RT = RR[iRT]
    T4RT = f4Telectrical(t4RT)

    T4dRdT = []
    dlogRdT = []
    d2logRdT2 = []
    T4d2RdT2 = []
    for direction in ['heat','cool']:
        ii = []
        if direction=='heat':
            aa = np.where(T4TR[1:]-T4TR[:-1] < 0)[0]
            if len(aa) > 0:
                ii = np.r_[0:aa[0]]
        else:
            aa = np.where(T4TR[1:]-T4TR[:-1] > 0)[0]
            if len(aa) > 0:
                ii = np.r_[aa[-1]:len(R4TR)]
        if len(ii)>0:
            f4TR = interpolate.interp1d(T4TR[ii],R4TR[ii],fill_value='linear')
            T = np.linspace(T4TR[ii[0]],T4TR[ii[-1]],100)
            n2filter = 5
            R = filter_timeseries(f4TR(T),n2filter,pOpts.timeLimits.filter_type)  
            dT = T[1]-T[0]
            dR = R[1:]-R[:-1]
            d2R = R[2:]-2*R[1:-1]+R[:-2]
            x1 = T[:-1]+dT/2
            y1 = dR/dT *2/(R[1:]+R[:-1])
            x2 = T[1:-1]
            y2 = d2R/dT**2 * R[1:-1]**-2
            y2 = filter_timeseries(y2,n2filter,pOpts.timeLimits.filter_type)
        else:
            x1 = []
            y1 = []
            x2 = []
            y2 = []
        T4dRdT.append(x1)
        dlogRdT.append(y1)
        T4d2RdT2.append(x2)
        d2logRdT2.append(y2)

    # n2smooth =int(len(R4TR)/10)*2+1
    # n2smooth = 20
   # print('n2smooth',n2smooth)
    #quit()
    # dRdT = filter_timeseries(dRdT_raw,n2smooth,pOpts.timeLimits.filter_type)
    # dlogRdT = 2/(R4TR[1:]+R4TR[:-1]) * dRdT
    # T4dRdT = (T4TR[1:]+T4TR[:-1])/2
    
    try:
        R_lowV = dataSet.Electrical.R_lowV
        dR_lowV = dataSet.Electrical.dR_lowV 
    except:
        R_lowV = 1
        dR_lowV = 1
    try:        
        rho_lowV = R_lowV*pOpts.sample.AbyL_for_resisitivty
    except:
        rho_lowV = 1
    try:
        k_lowV = Lorenz*300/rho_lowV
    except:
        k_lowV = 100
        print('No lowV data found')

    rho4RT = R4RT*pOpts.sample.AbyL_for_resisitivty

    # Lorenz = 2.44e−8 #W Ohm K^−2
    Lorenz = np.pi**2/3.0 * (1.380649e-23 / 1.60217663e-19)**2
    k4kT = Lorenz * T4RT/rho4RT # W Ohm /K^2 * K / (Ohm m) = W/m/K


    n_moles = pOpts.sample.mass/(pOpts.sample.molar_mass*1e-3)
    h4TE = E4TE/n_moles

    if pOpts.PMTvsE.plot_derivatives:
        dTdt = np.true_divide(np.gradient(T),np.gradient(t4T))
        #Downsample R to 100
        n_downsample = 50
        t4R_2 = np.linspace(np.min(t4R),np.max(t4R),n_downsample)
        f1 = interpolate.interp1d(t4R, R, fill_value='quartic')
        R_2 = f1(t4R_2)            
        dRdt = np.true_divide(np.gradient(R_2),np.gradient(t4R_2))
        dRdT = np.true_divide(np.gradient(R4TR),np.gradient(T4TR))
        
    Tlimits = pOpts.PMTvsE.Tlimits4plot

    gsFig2use = PMTvsE_gsFigs["p_and_T"]
    plt.figure(gsFig2use.figN)
    plt.gcf().sca(gsFig2use.axes[0])

    mrkr = '-'
    plt.plot(t4V*1e6,power,mrkr)

    plt.ylabel('Power (W)')
    plt.xlabel('Time ($\mu$s)')
    text4title = pOpts.sample.material + ' ' + str(pOpts.sample.pressure) + 'GPa'
    plt.suptitle(text4title)
    if pOpts.PMTvsE.sequenceOfPDFsBoolean:
        plt.ylim(pOpts.PMTvsE.plimits4sequence)
    
    ax0t = plt.gcf().sca(gsFig2use.axes[1])
    if pOpts.multipleDataSets:
        mrkr = '--'
    else:
        mrkr = 'r-'
        ax0t.tick_params(axis='y', colors='r')
        ax0t.spines['right'].set_color('red')
        ax0t.yaxis.label.set_color('red')
    plt.ylabel('Temperature (K)')
    plt.xlabel('Time ($\mu$s)')

    plt.plot(t4T*1e6,TT,mrkr)  
    if Tlimits != []:
        plt.ylim(Tlimits)
    # if pOpts.PMTvsE.sequenceOfPDFsBoolean:
    #     plt.ylim(pOpts.PMT.Tlimits4sequence)
    

    if pOpts.PMTvsE.overlay_RT:
        plt.figure(PMTvsE_gsFigs["R_and_T"].figN)
        ax0 = PMTvsE_gsFigs["R_and_T"].axes[0]
        plt.plot(t4R*1e6,R,'-')
        plt.ylabel('Resistance ($\Omega$)')
        plt.xlabel('Time ($\mu$s)')

        ax0t = ax0.twinx()
        # cc = next(ax0._get_lines.prop_cycler)['color']
        cc = ax0._get_lines._cycler_items[ax0._get_lines._idx]['color']
        plt.plot(R4TR,T4TR,'-',color=cc)
        plt.plot(R_lowV, 300,'*',color=cc)
        RK = dataSet.sample.R_Keithley 
        if RK != []:
            plt.plot(RK,300,'.',color=cc)
        plt.xlabel('Resistance ($\Omega$)')
        plt.ylabel('Temperature (K)')
        plt.ylim(Tlimits)


    plt.figure(PMTvsE_gsFigs["TR"].figN)
    ax0 = PMTvsE_gsFigs["TR"].axes[0]
    plt.xlabel('Temperature (K)')
    if Tlimits != []:
        plt.xlim(Tlimits)
    plt.plot(T4RT,R4RT,'-')
    cc = plt.gca().lines[-1].get_color()
    plt.plot(T4TR,R4TR,'-', color = cc)
    plt.plot(300, R_lowV, '*',color=cc)
    plt.ylabel('Resistance ($\Omega$)')
    plt.ylim(pOpts.PMTvsE.Rlimits_vs_temperature)
    if Tlimits != []:
        plt.xlim(Tlimits)

    plt.figure(PMTvsE_gsFigs["Trho"].figN)
    ax0 = PMTvsE_gsFigs["Trho"].axes[0]       
    plt.plot(T4RT,rho4RT*1e8,'-')
    plt.plot(300, rho_lowV*1e8, '*',color = plt.gca().lines[-1].get_color())
    plt.ylabel('Resistivity ($\mu\Omega$ cm)')
    plt.xlabel('Temperature (K)')
    if Tlimits != []:
        plt.xlim(Tlimits)
    if pOpts.PMTvsE.rho_limits_vs_temperature != []:
        plt.ylim(pOpts.PMTvsE.rho_limits_vs_temperature)


    plt.figure(PMTvsE_gsFigs["Tk"].figN)
    ax0 = PMTvsE_gsFigs["Trho"].axes[0]       
    plt.plot(T4RT,k4kT,'-')
    plt.plot(300, k_lowV, '*',color = plt.gca().lines[-1].get_color())
    plt.ylabel('$k$, $LT/r$ (W/m/K)')
    plt.xlabel('Temperature (K)')
    if Tlimits != []:
        plt.xlim(Tlimits)
    if pOpts.PMTvsE.rho_limits_vs_temperature != []:
        plt.ylim(pOpts.PMTvsE.k_limits_vs_temperature)

    for ii,direction in zip([0,1],['heat','cool']):
        if "dlogRdT" in PMTvsE_gsFigs:
            plt.figure(PMTvsE_gsFigs["dlogRdT"].figN)
            ax0 = PMTvsE_gsFigs["dlogRdT"].axes[ii]    
            plt.gcf().sca(ax0)   
            plt.plot(T4dRdT[ii],dlogRdT[ii],'-')
            plt.ylabel('%sing\n dlogR/dT (1/K)' % direction)
            plt.xlabel('Temperature (K)')
            if Tlimits != []:
                plt.xlim(Tlimits)
            plt.ylim(pOpts.PMTvsE.dlogRdT_limits)

        if "d2logRdT2" in PMTvsE_gsFigs:
            plt.figure(PMTvsE_gsFigs["d2logRdT2"].figN)
            ax0 = PMTvsE_gsFigs["d2logRdT2"].axes[ii]    
            plt.gcf().sca(ax0)   
            plt.plot(T4d2RdT2[ii],d2logRdT2[ii],'-')
            plt.ylabel('%sing\n dlog2R/dT2 (K$^{-2}$)' % direction)
            plt.xlabel('Temperature (K)')
            if Tlimits != []:
                plt.xlim(Tlimits)
            # plt.ylim(pOpts.PMTvsE.dlogRdT_limits)

    plt.figure(PMTvsE_gsFigs["TE"].figN)
    ax0 = PMTvsE_gsFigs["TE"].axes[0]
    plt.plot(T4TE, E4TE*1e6, '-')
    plt.xlabel('Temperature (K)')
    plt.ylabel('Joule-heating Energy ($\mu$J)')
    if Tlimits != []:
        plt.xlim(Tlimits)
    plt.ylim(pOpts.PMTvsE.energy_limits)

    plt.figure(PMTvsE_gsFigs["Th"].figN)
    ax0 = PMTvsE_gsFigs["Th"].axes[0]
    plt.plot(T4TE, h4TE*1e-6, '-')
    plt.xlabel('Temperature (K)')
    plt.ylabel('h (MJ/mol)')
    if Tlimits != []:
        plt.xlim(Tlimits)


    # plt.gcf().sca(ax10_maxTP)
    # plt.plot(np.max(power),np.max(T),'o')
    # plt.ylabel('Max. Temperature (K)')
    # plt.xlabel('Max. Power (W)')
    # plt.ylim(Tlimits)

    # plt.gcf().sca(ax10_maxTE)
    # plt.plot(E4TE[-1]*1e3,T4TE[-1],'o')
    # plt.ylabel('Max. Temperature (K)')
    # plt.xlabel('Heat (mJ)')
    # plt.ylim(Tlimits)

    # Save values for processed json
    dataSet.T_v_E = {
        't4V':list(t4V), 
        'power':list(power), 
        't4T':list(t4T),
        'T4T':list(TT)
        }
    dataSet.T_v_E["T4RT"] = list(T4RT)
    dataSet.T_v_E["R4RT"] = list(R4RT)
    dataSet.T_v_E["T4TR"] = list(T4TR)
    dataSet.T_v_E["R4TR"] = list(R4TR)
    dataSet.T_v_E["R_lowV"] = R_lowV
    dataSet.T_v_E["rho4RT"] = list(rho4RT)
    dataSet.T_v_E["rho_lowV"] = rho_lowV
    dataSet.T_v_E["k4kT"] = list(k4kT)
    dataSet.T_v_E["k_lowV"] = k_lowV
    dataSet.T_v_E["T4TE"] = list(T4TE)
    dataSet.T_v_E["E4TE"] = list(E4TE)
    dataSet.T_v_E["h4TE"] = list(h4TE)

    if pOpts.calorimetry != []:
        denominator = np.gradient(T4TE)
        n2smooth =int(50*len(T4TE)/(np.max(T4TE)-np.min(T4TE)))*2+1
        # denominator = filter_timeseries(denominator,n2smooth,pOpts.timeLimits.filter_type)
        Cp_total = np.true_divide(np.gradient(E4TE),denominator) #J/K
        Cp_total = filter_timeseries(Cp_total,n2smooth,pOpts.timeLimits.filter_type) #smooth Cp
        if pOpts.PMTvsE.plot_JmolK:
            print('n moles = %.2E' % n_moles)
            Cp = Cp_total/n_moles
            if 0:
                print('density',pOpts.sample.rho)
                print('volume',pOpts.sample.volume)
                print('mass',pOpts.sample.mass)
                print('n_moles',n_moles)
                quit()
        else:
            Cp = Cp_total /pOpts.sample.mass #J/kg/K
        if 0:
            a = np.argmin(np.abs(T4TE-pOpts.calorimetry.T_for_latent[0]))
            b = np.argmin(np.abs(T4TE-pOpts.calorimetry.T_for_latent[1]))
        else:    
            a = np.argmin(np.abs(t4TR-pOpts.calorimetry.time_for_latent[0]))
            b = np.argmin(np.abs(t4TR-pOpts.calorimetry.time_for_latent[1]))
        if b>a:
            pOpts.calorimetry.pixels4L = np.r_[a:b]
        if dataSet.fileI.file_number == pOpts.calorimetry.file_number_for_latent:
            T4L = T4TE[pOpts.calorimetry.pixels4L]
            Cp_total4L= Cp_total[pOpts.calorimetry.pixels4L]
            Cp4L = Cp[pOpts.calorimetry.pixels4L] #J/kg/K or J/mol/K
            ii = np.argmax(Cp4L)
            T_melt = T4L[ii]
            print('T melt = '+str(np.round(T_melt)) + ' K')
            de_melt = np.trapz(Cp4L,T4L) #J/kg or J/mol
            de_bknd= np.trapz([Cp4L[0],Cp4L[-1]],[T4L[0],T4L[-1]]) #J/kg or J/mol
            latent_heat = de_melt-de_bknd #J/kg or J/mol
            if pOpts.PMTvsE.plot_JmolK:
                print('LATENT HEAT <= %.1f kJ/mol' % (latent_heat*1e-3))
                print('= %.2f J/mol/K x T_melt' % (latent_heat/T_melt))
                print('= %.2f R x T_melt' %(latent_heat/T_melt/8.31))
                DL_limit = 3*8.31 #J/mol/K
            else:
                print('LATENT HEAT <= '+str(latent_heat*1e-3)+' kJ/kg')
                DL_limit = 3*8.31/pOpts.sample.molar_mass*1e3 #J/kg/K
    
            #Failed Attempt to find lower bound - Failure because
            # deltaT =(T4L[-1]-T4L[0])
            # r2  =  pOpts.sample.length/pOpts.sample.length_total
            # L_lower = de_melt*r2 - de_bknd + 3*DL_limit *deltaT / r2
            # print('de_melt',de_melt*1e-3)
            # print('de_bknd',de_bknd*1e-3)
            # print('3R deltaT', 3*DL_limit*deltaT*1e-3)
            # if pOpts.PMTvsE.plot_JmolK:
            #     print('L >=',L_lower*1e-3,'kJ/mol')
                # print('=',L_lower/T_melt,'J/mol/K x T_melt')
            dataSet.T_v_E["latent_heat"] = latent_heat
            dataSet.T_v_E["T4L"] = list(T4L)
            dataSet.T_v_E["Cp_total4L"] =list(Cp_total4L)
            dataSet.T_v_E["Cp4L"] = list(Cp4L)
        dataSet.T_v_E["Cp"] = list(Cp)
        dataSet.T_v_E["Cp_total"] = list(Cp_total)
        plt.figure(PMTvsE_gsFigs["CpT"].figN)
        ax0 = PMTvsE_gsFigs["CpT"].axes[0]
        
        plt.plot(T4TR,Cp,'-')
        if pOpts.PMTvsE.plot_JmolK:
            plt.ylabel('c$_{max}$ (J/mol/K)')        
        else:
            plt.ylabel('c$_{max}$ (J/kg/K)')        
        plt.xlabel('Temperature (K)')
        if Tlimits != []:
            plt.xlim(Tlimits)
        if pOpts.PMTvsE.CmaxLimits != []:
            plt.ylim(pOpts.PMTvsE.CmaxLimits)
    #   except:
    #     print('WARNING in _process_PMTvsE.py: failed to calculate Cp, perhaps because of savgol filter')
    #     return()
    
        if dataSet.fileI.file_number == pOpts.calorimetry.file_number_for_latent:
            #plt.plot(T4L,Cp4L,'r-')
            #verts =list(zip(T4L,Cp4L))
            verts = np.c_[np.r_[T4L[0],T4L,T4L[-1]],np.r_[Cp4L[0],Cp4L,Cp4L[-1]]]
            poly = Polygon(verts,facecolor=pOpts.calorimetry.color_for_latent, edgecolor='0.5',alpha=0.5)
            ax0.add_patch(poly)
            Cp_pre = Cp4L[0]
            Cp_post = Cp4L[-1]
            Cp_bknd = (Cp_pre+Cp_post)/2
            xlimits = plt.xlim()
            ylimits = plt.ylim()
            # plt.plot([xlimits[0],T4L[0]],[Cp_pre,Cp_pre],'g')
            # plt.plot([T4L[-1], xlimits[1]],[Cp_post,Cp_post],'g' )
            plt.plot(xlimits,[DL_limit,DL_limit],'--',color = [0.5, 0.5, 0.5])
            plt.ylim(0,)
            
            # Plot model on T-E
            if pOpts.PMTvsE.plot_JmolK:
                rr = pOpts.sample.mass/(pOpts.sample.molar_mass*1e-3) #mol
            else:
                rr = pOpts.sample.mass #kg            
            Cp_total_bknd = Cp_bknd*rr #J/K
            L_total = latent_heat*rr #J
            T_model = [T4TE[0],T_melt,T_melt,T4TE[-1]]
            a = E4TE[0]
            b = a + (T_melt-T4TE[0])*Cp_total_bknd
            c = b + L_total
            d = c + (T4TE[-1]-T_melt)*Cp_total_bknd
            E_model = np.array([a,b,c,d])
            
            
            plt.figure(PMTvsE_gsFigs["TE"].figN)
            ax0 = PMTvsE_gsFigs["TE"].axes[0]
            if 0:
                plt.plot(E_model*1e3,T_model,color=pOpts.calorimetry.color4L)
            print('C meas is %.4f uJ/K' % (Cp_total_bknd*1e6))
            print('L meas is %.2f uJ' % (L_total*1e6))
            print('Lmeas/Cmeas = %i K' % (L_total/Cp_total_bknd))
            # B.S. attempt to find a lower bound
            print('LATENT HEAT >= L_meas/C_meas * 3R = %.3f kJ/mol' % (L_total/Cp_total_bknd*3*8.31*1e-3))
            print('= %.2f J/mol/K x T_melt' % (L_total/Cp_total_bknd*3*8.31/T_melt))
            print('= %.2f R x T_melt' %(L_total/Cp_total_bknd*3/T_melt))
            #T4L = T4TE[pixels4L]
            #Cp_total4L= Cp_total[pixels4L]
            #Cp4L = Cp[pixels4L] #J/g K
            #latent_heat = np.trapz(Cp4L,T4L)-np.trapz([Cp4L[0],Cp4L[-1]],[T4L[0],T4L[-1]])




    if pOpts.PMTvsE.plot_derivatives:
        plt.figure(11)
        plt.gcf().sca(ax11_0)
        plt.plot(t4T*1e6,dTdt,'-')
        plt.xlabel('Time ($\mu$s)')
        plt.ylabel('dT/dt (K/$\mu$s)')
        ax11_0t = ax11_0.twinx()
        plt.plot(t4R_2,dRdt,'-')
        #plt.xlabel('t (us)')
        plt.ylabel('dR/dt ($\Omega$/$\mu$s)')
        
     #   plt.ylim(0.1,0.5)

        plt.gcf().sca(ax11_1)
        #plt.plot(t4T,dTdt,'o-')
        plt.plot(T,dTdt,'-')
        plt.xlabel('Temperature (K)')
        plt.ylabel('dTdt (K/$\mu$s)')
        
        plt.gcf().sca(ax11_2)
        #plt.plot(t4T,dTdt,'o-')
        plt.plot(T4TR,dRdT,'-')
        plt.xlabel('Temperature (K)')
        plt.ylabel('dR/dT ($\Omega$/K)')
        plt.suptitle(text4title)


    return
