import numpy as np
from scipy.interpolate import interp1d
import pdb
import copy

from .load_EOS_Tables import NaCl_B1_300K_Brown
from ._jcpds import jcpds

def Debye(xs,n):
    D = []
    for x in xs:
        t = np.linspace(0.01, x, 1000)
        D.append(n/x**n * np.trapz(t**n/(np.exp(t)-1),t))
    return(np.array(D))

def BM3(V0,K0,Kprime,V):
    P = 3/2*K0*((V0/V)**(7/3)-(V0/V)**(5/3))*(1-3/4*(4-Kprime)*((V0/V)**(2/3)-1))
    return(P)
    
def Vinet(V0,K0,Kprime,V):
    r = V/V0
    f = 1-r**(1/3)
    P = 3*K0*r**(-2/3)*f*np.exp(3/2*(Kprime-1)*f)
    return(P)

def BM3orVinet(EOS,V):
    if EOS.func_form == 'Vinet':
        P = Vinet(EOS.V0,EOS.K0,EOS.Kprime,V)
    else:
        P = BM3(EOS.V0,EOS.K0,EOS.Kprime,V) 
    return(P)

def Additive_Pth(EOS,V,T):
    if EOS.thermal_func_form in ['MGD','Chidester']:
        return(MGD_Pth(EOS,V,T))
    elif EOS.thermal_func_form == 'Dorogokupets':
        if 0: #debugging
            a = Einstein_thermal(EOS,V,T)[0]
            a2 = MGD_Pth(EOS,V,T)
            b =  Dorogokupets_electronic(EOS,V,T)[0]
            print('Ein/MGD range =', a[0]/a2[0],a[-1]/a2[-1])
            print('a range',a[0],a[-1],'GPa')
            print('a2 range',a2[0],a2[-1],'GPa')
            print('b range', b[0], b[-1],'GPa')
            # quit()
        return(Einstein_thermal(EOS,V,T)[0] + Dorogokupets_electronic(EOS,V,T)[0])
    elif EOS.thermal_func_form == 'Ichikawa':
        return(Ichikawa_Pth(EOS,V,T))
    elif EOS.thermal_func_form == 'Dewaele':
        return(MGD_Pth(EOS,V,T) + Dewaele_P_elec_mag(EOS,V,T)) 
    elif EOS.thermal_func_form == 'alpha K_T':
        return(MGD_Pth(EOS,V,T) + EOS.thermal_params['alpha K_T']*(T-300)) 
    elif EOS.thermal_func_form == 'Fei':
        return(MGD_Pth(EOS,V,T) + Fei_P_electronic(EOS,V,T)) 
    else:
        raise Exception('thermal func form not MGD, Anderson-McHardy, Dorogokupets, or Dewaele.')

def MGD_Pth(EOS,V,T):
    # print('MGD_Pth...')
    # print(EOS.name)
    # if 'Fe' in EOS.name:
    #     print(EOS.__dict__)
    # print(EOS.name)
    # T = 3400
    kB = 1.38e-23 #J/atom/K
    gamma = EOS.gamma0*(V/EOS.V0)**EOS.q    
    theta = EOS.theta0*np.exp((EOS.gamma0-gamma)/EOS.q) 
    if EOS.thermal_func_form == "Chidester":
        theta = np.r_[EOS.theta0]
    x = theta/T
    xref = theta/EOS.Tref
    if isinstance(x,float):
        x = np.r_[x]
    if isinstance(xref, float):
        xref = np.r_[xref]
    D = Debye(x,3)
    Dref = Debye(xref,3)
    nn = EOS.n_atoms_per_V 
    Eth_T = 3*nn*kB*D*T # atoms/unit cell * J/atom/K * K = J/unit cell
    Eth_Tref = 3*nn*kB*EOS.Tref*Dref
    # if EOS.gamma0 == 1.11:
    #     # MIOZZI MISTAKE ??
    #     Eth_T *= x**2
    #     Eth_Tref *= xref**2
    Pth = gamma/(V*1e-30)*(Eth_T-Eth_Tref) * 1e-9 # J/unit cell/(m^3/unit cell)* 1 GPa/10^9 Pa = GPa
    if 0:
        print('material:',EOS.name)
        print('D:', D)
        print('Eth:', Eth_T, 'J/unit cell')
        print('Eth ref:',Eth_Tref)
        print('T:',T)
        print('gamma:',gamma)
        print('gamma_0:',EOS.gamma0)
        print('Pth:',Pth,'GPa')
    # if isinstance(T,np.ndarray):
    return(Pth)

def Anderson_McHardy_Pth(EOS,T):
    deltaT = T-EOS.Tref
    alpha_T = EOS.alpha0 + EOS.d_alpha_dt * deltaT
    K0_T = EOS.K0 + EOS.dk0dt * deltaT
    Pth = alpha_T*K0_T*deltaT
    return(Pth)

def Einstein_thermal(EOS,V,T):
    kB = 1.38e-23 #J/atom/K
    # Note1: Dorokupets texts keeps gamma_inf, but Table 1 shows gamma_inf = 0 for all Fe phases 
    # Note2: we use 'q' instead of 'beta' for consistency with MGD_Pth
    x = V/EOS.V0 # defined after eqn 16
    gamma = EOS.gamma0 * x**EOS.q # eqn 13 with gamma_inf = 0 
    # print('gamma_th[0]',gamma[0])
    if 1:#EOS.q != 0:
        theta = EOS.theta0 * np.exp(EOS.gamma0/EOS.q * (1-x**EOS.q)) #eqn 15 with gamma_inf = 0
    # else:
    #     theta = EOS.theta0 * x/EOS.gamma0 # GUESS!
    difference = 1/(np.exp(theta/T) - 1) - 1/(np.exp(theta/EOS.Tref)-1)
    nn = EOS.n_atoms_per_V
    Pth = 3*nn*kB*gamma/(V*1e-30) * theta * difference *1e-9# GPa eqn 10 with n = 1 (number of atoms per f.u., gas constant in atomic units (i.e. kB)) 
    Tstar = theta/T
    Cv = 3*kB*Tstar**2*np.exp(Tstar)/(np.exp(Tstar)-1)**2 # J/atom/K
    dPdTv = gamma/(V/nn*1e-30)*Cv #Pa   
    return(Pth,Cv,dPdTv)

def Ichikawa_Pth(EOS,V,T):
    x = V/EOS.V0
    gamma = EOS.gamma0*x**EOS.q
    kB = 1.38e-23
    def Eth(T):
        return(3*EOS.n_atoms_per_fu *kB*(T + EOS.e_0 * x**EOS.g * T**2))
    Eth_T = Eth(T)
    Eth_Tref = Eth(EOS.Tref)
    Pth = gamma/V*(Eth_T-Eth_Tref) 
    return(Pth)
        #gamma = gamma0*(1+a*(x**b -1))
        # a = 1, so gamma = gamma0*(x**b), so b = q
        # Pth = gamma/V* Eth

def Dorogokupets_electronic(EOS,V,T):
    kB = 1.38e-23 #J/atom/K
    x = V/EOS.V0
    ee = EOS.e0 * x**EOS.g #1/K
    difference = np.array(T)**2-EOS.Tref**2
    P_e = 3/2*EOS.n_atoms_per_V*kB*ee*EOS.g/(V*1e-30) * difference *1e-9 #GPa. Eqn 17
    Cv_e = 3*kB*ee*T #J/atom/K
    dPdTv_e = EOS.g*Cv_e/(V/EOS.n_atoms_per_V*1e-30) #Pa/K
    return(P_e,Cv_e,dPdTv_e)

def Dewaele_P_elec_mag(EOS,V,T):
    kB = 1.38e-23 #J/atom/K .
    x = V/EOS.V0
    V_M3perATOM = V/EOS.n_atoms_per_V*1e-30  #m^3/atom
    prefactor_mag  = 3*kB/(2*V_M3perATOM ) * EOS.m * EOS.a0 * x**EOS.m * 1e-9 #GPa/K^2
    prefactor_elec = 3*kB/(2*V_M3perATOM ) * EOS.g * EOS.e0 * x**EOS.g * 1e-9 #GPa/K^2
    difference = np.array(T)**2 - EOS.Tref**2
    Pth = (prefactor_elec+prefactor_mag)*difference
    return(Pth)

def Fei_P_electronic(EOS,V,T):
    tp = EOS.thermal_params
    Cv_e_by_T = tp["beta_0"]*(V/EOS.V0)**tp["k"] # J/kg/K^2
    V_SI = V*1e-24/EOS.n_atoms_per_V * 6.022e23 / EOS.molecular_mass*1e-3 # m^3/atom  * atom/mol * mol/g * g/kg
    Pth_e =tp["gamma_e"]/V_SI*Cv_e_by_T * 0.5*(T**2-EOS.Tref**2) * 1e-9 # GPa 
    return(Pth_e)

def AndersonGruneisen_alpha(EOS,V):
    eta = V/EOS.V0
    print('eta =',eta)
    return(EOS.alpha0*np.exp(-EOS.delta0/EOS.kappa*(1-eta**EOS.kappa)))

def total_pressure(EOS,V,T):
    if EOS.thermal_func_form == 'Anderson-Gruneisen':
        alpha = AndersonGruneisen_alpha(EOS,V)
        print('alpha =',alpha)
        V /= (1 + alpha*(T-EOS.Tref))
    else: # WEIRD that I need this for _XRD_functions.py
        V = V#/= [1]
    if EOS.thermal_func_form == 'Anderson-McHardy':
        EOS_T = copy.copy(EOS)
        deltaT = T-298 
        # Equations 3-5 of McHardy
        EOS_T.alpha = EOS.alpha0 + EOS.d_alpha_dt
        EOS_T.K0 += EOS.dk0dt * deltaT
        EOS_T.Kprime += EOS.dk0pdt * deltaT
        P = BM3orVinet(EOS_T,V)+Anderson_McHardy_Pth(EOS,T)
        return(P)
    else:
        P = BM3orVinet(EOS,V)
        if EOS.thermal_func_form in ['MGD','Dorogokupets','Dewaele','Fei','Chidester','alpha K_T']:
            P = P + Additive_Pth(EOS,V,T)
    return(P)

def total_Gruneisen(EOS,V,T):
    if EOS.thermal_func_form == 'Dorogokupets':
        Cv = total_Cv(EOS,V,T) # J/atom/K
      #  print('Cv = %.1E J/atom/K = %i J/mol/K'% (Cv, Cv*6.022e23))
        dPdTv = total_dPdTv(EOS,V,T) #Pa/K
        gamma = V/EOS.n_atoms_per_V*1e-30/Cv * dPdTv #m3/atom
    elif EOS.thermal_func_form in ['MGD','Ichikawa']:
        gamma =  EOS.gamma0 * (V/EOS.V0)**EOS.q
    elif EOS.thermal_func_form == 'Anderson-Gruneisen':
        raise Exception('Anderson-Gruneisen formalism seems to contain no information about entropy, I do not see a way to calculate gamma, Cp, or Cv.')
    else:
        raise Exception('Total gruneisen not calculated')
    return(gamma)

def total_Cv(EOS,V,T):
    if EOS.thermal_func_form == 'Dorogokupets':
        return(Einstein_thermal(EOS,V,T)[1]+Dorogokupets_electronic(EOS,V,T)[1])
    else:
        raise Exception('No total Cv calculation coded.')

def total_dPdTv(EOS,V,T):
    if EOS.thermal_func_form == 'Dorogokupets':
        return(Einstein_thermal(EOS,V,T)[2]+Dorogokupets_electronic(EOS,V,T)[2])
    else:
        raise Exception('No total dPdTv calculation coded.')

# def MieGrunP(EOS,T,V):    
#     P1 = BM3orVinet(EOS,V)  
#     P2 = Additive_Pth(EOS,V,T)
#     P = P1+P2
#     # if EOS.
#     return(P)

class EOS_class:
    def __init__(self, name = 'Fe',citation=None,V0 = 10, K0 = 200, Kprime = 4,
        molecular_mass = 1, # g/mol
        gamma0 = 2, gamma_inf = 0,
        theta0 = 200, q = 1, n_atoms_per_fu = 1, n_fu_per_V = 1,
        Tref = 300, func_form = 'BM3',thermal_func_form = 'MGD',
        alpha0 = 1e-5, delta0 = 6, kappa = 1.4,
        a0 = 0, m = 1, e0 = 1e-4,g = 1, 
        c_by_a = 1.633, d_cbya_dT = 0,
        jcpds = None,thermal_params = {}):
        self.name = name
        self.citation = citation
        self.n_atoms_per_fu = n_atoms_per_fu #atoms per formula unit
        self.n_fu_per_V = n_fu_per_V
        self.n_atoms_per_V = n_atoms_per_fu * n_fu_per_V 
        self.molecular_mass = molecular_mass
        if jcpds == None:
            self.V0 = V0 #Angstroms^3 per unit cell
            self.K0 = K0
            self.Kprime = Kprime
            self.gamma0 = gamma0
            self.gamma_inf = gamma_inf
            self.theta0 = theta0
            self.q = q

            self.Tref = Tref
            ffs = ['BM3','Vinet']
            if not(func_form in ffs):
                raise Exception('func_form must be one of', ffs)
            self.func_form = func_form
            tffs = ['MGD','Anderson-Gruneisen','Anderson-McHardy','Dorogokupets','Dewaele','Fei','Chidester','alpha K_T','Ichikawa']
            if not(thermal_func_form in tffs):
                raise Exception('thermal_func_form must be one of', tffs)
            self.thermal_func_form = thermal_func_form    
            self.alpha0 = alpha0
            self.delta0 = delta0
            self.kappa = kappa
            self.a0 = a0
            self.m = m
            self.e0 = e0
            self.g = g
            self.c_by_a = c_by_a
            self.d_cbya_dT = d_cbya_dT
            self.thermal_params = thermal_params
        else:   
            self.V0 = jcpds.v0
            self.K0 = jcpds.k0
            self.Kprime = jcpds.k0p0 
            self.Tref = 298 
            self.func_form = 'BM3'
            self.thermal_func_form = 'Anderson-McHardy'
            self.alpha0 = jcpds.alpha_t0
            self.c_by_a = jcpds.c0/jcpds.a0 
            self.d_alpha_dt = jcpds.d_alpha_dt
            self.dk0dt = jcpds.dk0dt
            self.dk0pdt = jcpds.dk0pdt

def load_B1_NaCl():
    Pmax = 23.68 #highest P of Brown 1999
    PP = np.linspace(0,Pmax,50)
    PP_table,VVperFU_table = NaCl_B1_300K_Brown()
    f = interp1d(PP_table,VVperFU_table)
    VV = f(PP)
    print('NaCl-B1 V0 per fu = %.2f A^3' % (VV[0]))
    return(PP,VV,Pmax)

def load_bcc_Fe():
    Pmax = 15 #GPa
    PP = np.linspace(0,Pmax,50)
    n = 2
    VV = (2.866*(1+PP/27.5)**-0.056)**3/n #Mao 1987
    print('bcc Fe V0 per fu = %.2f A^3' % (VV[0]))
    return(PP,VV,Pmax)

def load_lowP_aSiO2():
    Pmax = 60
    PP = np.linspace(0,60,100)
    poly = [-0.000538,0.076284,2.203]
    VV_cc_per_g = 1/np.polyval(poly,PP) #cm^3/g
    mol_mass = 60.1 #g/cc
    NA = 6.022e23
    VV = VV_cc_per_g * mol_mass /NA*1e24 #A^3/fu
    print('low P aSiO2 V0 per fu = %.2f A^3' % (VV[0]))
    return(PP,VV,Pmax)

def load_P_VperFU_by_EOS(name, Pmin=0, Pmax = 250, min_VbyV0=1/3, nPoints = 2000, print_log = True):
    EOS = load_EOS(name)
    if print_log: print('EOS',EOS)
    VV = np.linspace(EOS.V0, EOS.V0*min_VbyV0, nPoints) #A^3/unit cell
    PP = total_pressure(EOS,VV,np.r_[300])#EOS.Tref)
    # PP = BM3orVinet(EOS,VV)
    iMin = np.argmin(np.abs(PP-Pmin))
    iMax = np.argmin(np.abs(PP-Pmax))
    if print_log: print('%s V0 per fu = %.2f A^3' %(name,EOS.V0/EOS.n_fu_per_V))
    return(PP[iMin:iMax],VV[iMin:iMax]/EOS.n_fu_per_V)

def EOS_from_McHardy_JCPDS(name):
    folder = '/Users/zgeballe/Documents/Synchrotron_data/2023-Apr_HPCAT/McHardy_2023_JCPDS_SM_backup/'
    if name == 'hcp-Fe':
        fname = 'Fe_hcp_thermal_Edi_2023.jcpds'
        n_fu_per_V = 2
    jj = jcpds()#pressure=80)
    jj.load_file(folder+fname)
    EOS = EOS_class(name=name, n_fu_per_V = n_fu_per_V, jcpds = jj)
    return(EOS)
# name=name,V0 = 11.214*2,n_fu_per_V = 2, K0 = 163.4, Kprime = 5.38, gamma0 = 1.875, gamma_inf = 1.305, a0 = 3.7e-5, 
# m = 1.87,  e0 = 1.95e-4, g = 1.339, func_form = 'Vinet', thermal_func_form = 'Dewaele', c_by_a = 1.6)

class EOS_table:
    '''
    This class loads P-V numerical functions that inclue phase transitions (if there is one)
    It uses 2000 points from V/V0 = 1 to 0.4 (or smaller for argon)
    '''
    def __init__(self, material,print_log = True,min_VbyV0 = 0.4):
        if material == 'ruby': material = 'Al2O3'
        if material == 'Ar':
            min_VbyV0 = 0.1
        return_density_Boolean = True
        if material == 'Fe':
            PP_bcc,VV_bcc,Pmax_bcc = load_bcc_Fe()
            PP_hcp,VV_hcp = load_P_VperFU_by_EOS('hcp-Fe',Pmin=Pmax_bcc,min_VbyV0=min_VbyV0,print_log=print_log)
            PP = np.r_[PP_bcc,PP_hcp]
            VV = np.r_[VV_bcc,VV_hcp]
            self.g_per_mol_fu = 55.845
        elif material == 'NaCl':
            PP_B1, VV_B1, Pmax_B1 = load_B1_NaCl()
            PP_B2, VV_B2 = load_P_VperFU_by_EOS('NaCl-B2',Pmin=Pmax_B1,min_VbyV0=min_VbyV0,print_log=print_log)
            PP = np.r_[PP_B1,PP_B2]
            VV = np.r_[VV_B1,VV_B2]
            self.g_per_mol_fu = 22.9897 + 35.453 
        elif material == 'KCl':
            P_trans = 2.6 #GPa
            PP_B1, VV_B1 = load_P_VperFU_by_EOS('KCl-B1',Pmax=P_trans,min_VbyV0=min_VbyV0,print_log=print_log)
            PP_B2, VV_B2 = load_P_VperFU_by_EOS('KCl-B2',Pmin=P_trans,min_VbyV0=min_VbyV0,print_log=print_log)
            PP = np.r_[PP_B1,PP_B2]
            VV = np.r_[VV_B1,VV_B2]
            self.g_per_mol_fu = 39.0983 + 35.453
        elif material == 'KBr':
            P_trans = 2.3 #GPa
            PP_B1, VV_B1 = load_P_VperFU_by_EOS('KBr-B1',Pmax=P_trans,min_VbyV0=min_VbyV0,print_log=print_log)
            PP_B2, VV_B2 = load_P_VperFU_by_EOS('KBr-B2',Pmin=P_trans,min_VbyV0=min_VbyV0,print_log=print_log)
            PP = PP_B2
            VV = VV_B2
            self.g_per_mol_fu = 39.0983 + 79.90
        elif material == 'aSiO2':
            PP_1,VV_1,Pmax = load_lowP_aSiO2()
            PP_2,VV_2 = load_P_VperFU_by_EOS('aSiO2',Pmin = Pmax,min_VbyV0=min_VbyV0,print_log=print_log)
            PP = np.r_[PP_1,PP_2]
            VV = np.r_[VV_1,VV_2]
            self.g_per_mol_fu  = 28.0855 + 15.999*2
            # import matplotlib.pyplot as plt
            # plt.figure()
            # plt.plot(PP,VV)
            # plt.show()
            # quit()
        else:
            PP,VV = load_P_VperFU_by_EOS(material,min_VbyV0=min_VbyV0,print_log=print_log)
            if material == 'Al2O3':
                self.g_per_mol_fu  = 26.9815 * 2 + 15.999*3
            else:
                return_density_Boolean  = False
        self.pressure = PP # GPa
        self.volume_per_fu = VV # A^3
        Avogadro = 6.022e23
        if return_density_Boolean:
            self.density_g_cc = self.g_per_mol_fu / Avogadro /VV * 1e24 # g/mol * mol fu/fu* fu/A3 * A3/cc 
            self.density_kg_m3 = self.density_g_cc*1e3 

# Note hexagonal calculation 
# c_by_a = 1.6
# a = V0*2/np.sqrt(3)/c_by_a)**(1/3)
# c = c_by_a * a

def isentrope(EOS,
    P_ref,
    T_ref,
    V_max_by_V_ref = 1.4,
    max_V_by_V0_for_ref = 1,
    min_P = None,
    max_P = None):
    if not(EOS.thermal_func_form in ['MGD','Dorogokupets','Dewaele','Ichikawa','Anderson-Gruneisen']):
        raise Exception('isentrope not calculated for %s thermal functional form' % EOS.thermal_func_form)

    # max_V_by_V0_for_ref = 1.1
    # Find V_ref
    min_VbyV0 = 1/2 * max_V_by_V0_for_ref
    nPoints = 1000
    VV = np.linspace(EOS.V0*max_V_by_V0_for_ref, 
        EOS.V0*min_VbyV0,
        nPoints) #A^3/unit cell 
    PP = total_pressure(EOS,VV,T_ref)
    f = interp1d(PP,VV)
    if 0: # Debugging
        print('min P: %i \nmax P: %i' % (min(PP), max(PP)))
        pdb.set_trace()
    V_ref = f(P_ref)

    # # Calculate thermal Gruneisen parameter along an adiabat
    # gamma_th = total_Gruneisen(EOS,V2plot)
    # if 0:#EOS.thermal_func_form == 'MGD':
    #     gamma_th = EOS.gamma0 * (V2plot/EOS.V0)**EOS.q
    # else:
    #     alpha = 
    # print('gamma_th[0]',gamma_th[0])
    # quit()
    # Integrate temperature along adiabat
    V2plot = np.linspace(V_ref,V_ref*V_max_by_V_ref,1000)

    if 1:
        TT_S = [T_ref]
        GG_S = []
        for ii in np.r_[1:len(V2plot)]:
            a = V2plot[ii]; b = V2plot[ii-1] 
            vv = ((a+b)/2)
            dlogV = (a-b)/vv
            GG_S.append(total_Gruneisen(EOS,vv,TT_S[-1]))
            # print('gamma = %.2f' % gg)
            TT_S.append(TT_S[-1]*(1-GG_S[-1]*dlogV))
    # else: # Integrate using eqn 3 of Li et al. 2020
    #     a = gamma_th/V2plot
    #     integrand = (a[1:]+a[:-1])/2
    #     dV = V2plot[1]-V2plot[0]
    #     integral = [0]
    #     for i in integrand:
    #         integral.append(integral[-1]-i*dV)
    #     TT_S = T_ref*np.exp(integral)
    PP_S = total_pressure(EOS,V2plot,TT_S)
    if min_P != None:
        TT_S = np.array([T for i,T in enumerate(TT_S) if PP_S[i]>min_P])
        GG_S = np.array([G for i,G in enumerate(GG_S) if PP_S[i]>min_P])
        PP_S = np.array([P for i,P in enumerate(PP_S) if PP_S[i]>min_P])
    if max_P != None:
        TT_S = np.array([T for i,T in enumerate(TT_S) if PP_S[i]<max_P])
        GG_S = np.array([G for i,G in enumerate(GG_S) if PP_S[i]<max_P])
        PP_S = np.array([P for i,P in enumerate(PP_S) if PP_S[i]<max_P])
    return(PP_S,TT_S,GG_S)

def isentrope_ICB(T_ICB,EOS_name="Dorogokupets, 2017, liquid",include_inner_core=False):
    # EOS2use = copy.deepcopy(load_EOS('liquid-Fe'))
    # if EOS_modifications:
    #     EOS2use.gamma0 = EOS_modifications["gamma0"]
    #     EOS2use.q = EOS_modifications["q"]
    #     EOS2use.thermal_func_form = EOS_modifications["thermal_func_form"]
    #     EOS2use.citation = 'modified from %s' % EOS2use.citation
    EOS2use  = load_EOS(EOS_name)
    if EOS2use == []:
        raise Exception('EOS_name, %s, not successfully loaded' % EOS_name)
    if "hcp" in EOS2use.name:
        max_V_by_V0_for_ref=0.64
    elif "Komabayashi" in EOS2use.name:
        max_V_by_V0_for_ref = 0.7
    else:
        max_V_by_V0_for_ref=0.6
    PP,TT,gamma = isentrope(EOS2use,330,T_ICB,min_P=136,max_V_by_V0_for_ref=max_V_by_V0_for_ref)
    PP = PP[::-1]
    TT = TT[::-1]
    gamma = gamma[::-1]
    print('  T(ICB): %i K' % TT[-1])
    print('  T(CMB): %i K' % TT[0])
    if include_inner_core: # Add inner core
        P_IC,T_IC,gamma_IC = isentrope(EOS2use,330,T_ICB,
            V_max_by_V_ref=0.9,
            max_P=364.3572,
            max_V_by_V0_for_ref=0.6)
        PP = np.r_[PP,P_IC]
        TT = np.r_[TT,T_IC]
        gamma = np.r_[gamma,gamma_IC]
        print('  T(%.3f GPa): %i K' % (PP[-1],TT[-1]))
    return({'P':PP,'T':TT,'gamma':gamma,'EOS':EOS2use})

def Komabayashi_2014_Tmelt(P=0):
    #Data theifed...rather than coding up the thermodynamic model
    PP = [0,   25,  50,  100, 150, 250,350]
    TT = [1808,2380,2780,3360,4100,5430,6620]
    T_melt =interp1d(PP,TT)(P)
    return(T_melt)

def Komabayashi_2014_EOS(phase='fcc'):
    NA = 6.022e23 #fu/mol fu
    if phase == 'hcp':
        # Komabayashi 2014 table 2, hcp
        V0_cm3_mol = 6.753 ; V0_A3_per_fu = V0_cm3_mol * 1e24 / NA; n = 4
        EOS2load = EOS_class(V0 = V0_A3_per_fu*4, K0 = 163.4, Kprime = 5.38, alpha0 = 5.8e-5, delta0 = 5.1, kappa = 1.4, thermal_func_form='Anderson-Gruneisen')
    elif phase == 'fcc':
        # Komabayashi 2014 table 2, fcc
        V0_cm3_mol = 6.82 ; V0_A3_per_fu = V0_cm3_mol * 1e24 / NA; n = 4
        EOS2load = EOS_class(V0 = V0_A3_per_fu*4, K0 = 163.4, Kprime = 5.38, alpha0 = 7e-5, delta0 = 5.5, kappa = 1.4, thermal_func_form='Anderson-Gruneisen')
    elif phase == 'liquid':
        # Komabayashi 2014 table 2, liquid
        V0_cm3_mol = 6.88 ; V0_A3_per_fu = V0_cm3_mol * 1e24 / NA; n = 4
        EOS2load = EOS_class(V0 = V0_A3_per_fu*4, K0 = 148, Kprime = 5.8, alpha0 = 9e-5, delta0 = 5.1, kappa = 0.56, thermal_func_form='Anderson-Gruneisen')
    else:
        raise Exception('phase not listed')
    return(EOS2load)

def load_EOS(name):
    NA = 6.022e23 #fu/mol fu
    mass_Fe = 55.845
    EOS2load = []
    if name == 'Pt':
        #Fei
        EOS2load = EOS_class(name=name,V0 = 60.38, K0 = 277, Kprime = 4.95, gamma0 = 2.72, theta0 = 240, q = 0.5, n_fu_per_V = 4, func_form = 'BM3')
        # Matsui
        EOS2load = EOS_class(name=name,V0 = 60.38, K0 = 273, Kprime = 5.20, gamma0 = 2.70, theta0 = 230, q = 1.10, n_fu_per_V = 4, func_form = 'Vinet')
    if name == 'hcp-Fe' or name == 'Fe':
        # Fei 2016 
        n_fu_per_V = 2; n_atoms_per_fu = 1
        # cc/g to A3/uc: cc/g  * g/mol *  1e24 A3/cc / (NA atoms/mol) * atom/fu * fu/uc  = A3/uc 
        ccg_to_A3uc = mass_Fe * 1e24/NA * n_atoms_per_fu * n_fu_per_V
        EOS2load = EOS_class(name=name,n_fu_per_V = n_fu_per_V,
                 c_by_a = 1.6,
                #c_by_a = 1.59, d_cbya_dT = 0.02/(3000-300), # Zack's fit from Mar 15 rotation data
                # Fischer and Campbell 2015:
                    # c/a = 1.551 + (–2.6 × 10–6)*T + 0.0094*V + (1.5 × 10–6)*T*V +
                   # c_by_a = {'zero_vol_limit':1.551, 'a_T': -2.6e-6, 'a_V':0.0094,'a_VT': 1.5e-6},  # cm3/mol
                # Preferred: with V0 constraint
                V0 = ccg_to_A3uc/8.2695, K0 = 172.7, Kprime = 4.79, 
                # without constraining V0
                # V0 = ccg_to_A3uc/8.3602, K0 = 191.44, Kprime = 4.52,
            thermal_func_form = 'Fei', gamma0 = 1.74, q = 0.78,
            thermal_params = {'beta_0':0.07, 'k':1.34,'gamma_e':2})
        # EOS2load = EOS_class(name=name,V0 = 22.7, K0 = 172.7, Kprime = 4.79,  # Yikes extra term for electronic and anharmonic thermal pressure is another integral...too annoying to code up and debug!
        # Dewaele 2006
        # EOS2load = EOS_class(name=name,V0 = 11.214*2,n_fu_per_V = 2, molecular_mass = mass, K0 = 163.4, Kprime = 5.38, gamma0 = 1.875, gamma_inf = 1.305, a0 = 3.7e-5, 
        #         m = 1.87,  e0 = 1.95e-4, g = 1.339, func_form = 'Vinet', thermal_func_form = 'Dewaele', c_by_a = 1.6)
        # EOS2load = EOS_from_McHardy_JCPDS(name)
        # Dorogokupets thermal EOS
        if 0:
            EOS2load = EOS_class(name=name,citation='Dorogokupets hcp, 2016',
                V0 = 6.8175*1e24/NA * 2, n_fu_per_V = 2, K0 = 148.0, Kprime = 5.86, 
                gamma0 = 2.20, theta0 = 227, q = 0.01, e0 = 126e-6, g = -0.83,  
                func_form = 'Vinet', thermal_func_form='Dorogokupets')
            # HACK
            EOS2load.c_by_a = 1.6000003931049394
        # EOS2load = load_EOS('hcp-Fe-Miozzi')
        EOS2load.molecular_mass = mass_Fe
    if name == 'hcp-Fe-Miozzi':
        #Miozzi 2020 text "preferred"
        EOS2load = EOS_class(name=name,V0 = 22.81, K0 = 129, Kprime = 6.24, gamma0 = 1.11, q = 0.3, theta0 = 420, n_fu_per_V = 2, c_by_a = 1.6)
        # Miozzi 2020 Table alternatives
        # EOS2load = EOS_class(name=name,V0 = 22.80, K0 = 129, Kprime = 6.2, gamma0 = 1.11, theta0 = 420, q = 0.3, n_fu_per_V = 2,c_by_a = 1.6)
# # TSUJINO MGD MESSING
        # EOS2load = EOS_class(name=name,V0=22.80, K0=129, Kprime = 6.2, gamma0 = 1.95, theta0 = 420, q = 0.3, 
        #     Tref = 295,# Tref = 1273,
        #     n_fu_per_V=2,c_by_a = 1.6)

        # EOS2load = EOS_class(name=name,V0 = 22.4527, K0 = 165, Kprime = 5.44, gamma0 = 1.11, theta0 = 420, q = 0.3, n_fu_per_V = 2,c_by_a = 1.6)
        # EOS2load = EOS_class(name=name,V0 = 22.81, K0 = 125, Kprime = 6.5, func_form = 'Vinet', n_fu_per_V = 2,c_by_a = 1.6)
        # Miozzi 2020 using Miozzi and Dewaele data, without estimated std for pressures
        # EOS2load = EOS_class(name=name,V0 = 22.57, K0 = 153, Kprime = 5.39, gamma0 = 1.09, theta0 = 420, q = 0.26, n_fu_per_V = 2, c_by_a = 1.6)
    if name == 'fcc-Fe':
        # Komabayashi 2010 table 2, fcc
        V0_cm3_mol = 6.835 ; V0_A3_per_fu = V0_cm3_mol * 1e24 / NA; n_fu_per_V = 4
        EOS2load = EOS_class(name=name,V0 = V0_A3_per_fu*4, 
            K0 = 165.3, Kprime = 5.5, 
            alpha0 = 6.4e-5, delta0 = 6.5, kappa = 1.4,
            thermal_func_form='Anderson-Gruneisen')
        # Tsujino 2013 - two options including MGD
        EOS2load = EOS_class(name=name,V0 = 49.026, n_fu_per_V=4, K0=111.5, Kprime = 5.2, gamma0 = 2.28, theta0 = 340, q = -0.21, Tref = 1273)
        # Tsujino table quoting Campbell 2009
        # EOS2load = EOS_class(name=name,V0 = 47.00, n_fu_per_V = 4, K0=133, Kprime = 5, gamma0 = 1.95, theta0 = 470, q = 1.6, Tref = 295)
    if name == 'liquid-Fe':
        EOS2load = load_EOS("Dorogokupets, 2017, liquid")
    if name == 'Dorogokupets, 2017, liquid':
        # Dorogokupets
        EOS2load = EOS_class(name=name,citation='Dorogokupets, 2017',
            V0 = 7.957*1e24/NA, n_fu_per_V = 1, K0 = 83.7, Kprime = 5.97, 
            gamma0 = 2.033, theta0 = 263, q = 1.168, e0 = 198e-6, g = 0.884,  
            func_form = 'Vinet', thermal_func_form='Dorogokupets')
    if name == 'Ichikawa, 2014, liquid':
        EOS2load = EOS_class(name=name,citation='Ichikawa, 2014',
            V0 = 17.78, n_fu_per_V = 1, K0 = 24.6, Kprime = 6.65,
            Tref = 7000, 
            gamma0 = 1.85, 
            q = 0.35, # b is like q, since a = 1 
            e0 = 0.314e-4, g = -0.4,
            func_form = "Vinet", thermal_func_form = "Ichikawa")
    if name == 'Wagle, 2019, liquid': # GUESS WAGLE BASED ON ICHIKAWA COMPARISON
        EOS2load = EOS_class(name=name,citation='Wagle, 2019',
            V0 = 17.78, n_fu_per_V = 1, K0 = 24.6, Kprime = 6.65,
            Tref = 7000, 
#                gamma0 = 1.85-0.1, q = 0.35, 
            gamma0 = 1.94, q = 0.5, 
            e0 = 0.314e-4, g = -0.4,
            func_form = "Vinet", thermal_func_form = "Ichikawa")
        if 0: # Zack's guess for in between Wagle and Ichikawa
            EOS2load = EOS_class(name=name,citation='guess',
                V0 = 17.78, n_fu_per_V = 1, K0 = 24.6, Kprime = 6.65,
                Tref = 7000, 
               gamma0 = 2.05, q = 0.7, 
                e0 = 0.314e-4, g = -0.4,
                func_form = "Vinet", thermal_func_form = "Ichikawa")
    if name == 'Kuwayama, 2020, liquid':
        ccg_to_A3uc = mass_Fe * 1e24/NA * 1
        EOS2load = EOS_class(name=name,citation='Kuwayama, 2020',
            V0 = ccg_to_A3uc/7.03, n_fu_per_V = 1, K0 = 82.1, Kprime = 5.80,
            Tref = 1811, 
            gamma0 = 2.02,
            q = 0.63, # b is like q
            e0 = 0.68e-4, g = -1.0,
            func_form = "Vinet", thermal_func_form = "Ichikawa")
    if name == "Komabayashi, 2014, liquid":
        V_cm3_mol = 6.88
        EOS2load = EOS_class(name=name,citation='Komabayashi, 2014',
            V0 = V_cm3_mol * 1e24 / NA, n_fu_per_V = 1,
             K0 = 148, Kprime = 5.8,
            alpha0 = 9e-5, delta0 = 5.1,
            kappa = 0.56,
            Tref = 298,
            func_form = "Vinet",thermal_func_form='Anderson-Gruneisen')
    # TESTING Dorogokupets hcp EOS EOS2load = load_EOS('hcp-Fe')
    if name == "Anzellini, 2013, liquid": #TESTING ANZELLINI's EXTRAPOLATION
        EOS2load = load_EOS("Ichikawa, 2014, liquid")
        raise Exception('More coding needed to use gamma = 1.51, PREM densities')
        # Ichikawa P0, gamma = 1.51 = constant MGD EOS
        # EOS2load = EOS_class(name=name,citation='Anzellini, 2013',
        #     V0 = 17.78, n_fu_per_V = 1, K0 = 24.6, Kprime = 6.65,
        #     # Tref = 7000,  
        #     Tref = 300,
        #     gamma0 = 1.51, q = 0,
        #     func_form = "Vinet", thermal_func_form = "MGD")
        # EOS2load = EOS_class(name=name,citation='Anzellini, 2013', V0 = 7.957*1e24/NA, 
        #     n_fu_per_V = 1, K0 = 83.7, Kprime = 5.97, 
        #     gamma0 = 1.51, theta0 = 263, q = 0.0001, e0 = 198e-6, g = 0.884,  
        #     func_form = 'Vinet', thermal_func_form='Dorogokupets')

    if name == 'FeS':
        EOS2load = load_EOS('hcp-Fe-Miozzi')
        print('WARNING: USING Fe EOS for FeS')
    if name == 'Al2O3':
        # Alumina from Sergey
        EOS2load = EOS_class(name=name,V0 = 22.064, K0 = 194, Kprime  = 5, n_atoms_per_fu = 5)
        #Al2O3 Leonid from Sergey
        EOS2load = EOS_class(name=name,V0 = 22.064, K0 = 255, Kprime  = 5, n_atoms_per_fu = 5)
        #Dewaele and Torrent 2013
        EOS2load = EOS_class(name=name,V0= 255.45,K0 = 254.1, Kprime= 4.00, n_atoms_per_fu = 5, n_fu_per_V = 6, func_form='Vinet')
    if name == 'KCl-B1':
        #Walker 2002 Am Mineral
        V0_cc_per_mole = 37.50 #cc/mol
        V0_per_fu = V0_cc_per_mole/ NA *1e24 # A^3
        n = 4
        V0 = V0_per_fu*n
        EOS2load = EOS_class(name=name,V0 =V0, K0 = 17.7,Kprime = 5,n_atoms_per_fu = 2, n_fu_per_V = 4)
    if name == 'KCl-B2' or name == 'KCl': 
    # jcpds based on KCl B2 from Campbell and Heinz, 1991
        # EOS2load = EOS_class(V0 = 3.753**3, K0 = 28.7, Kprime = 4, n = 1)
        # Chidester 2021
        V0_cc_per_mole = 32.0
        V0_per_fu = V0_cc_per_mole/NA*1e24 #A^3
        EOS2load = EOS_class(name=name,V0 = V0_per_fu,K0 = 24,Kprime = 4.56,n_atoms_per_fu = 2, gamma0 = 2.9, q = 1.0,thermal_func_form = 'Chidester')
        # Dewaele 2012
        EOS2load = EOS_class(name = 'KCl-B2',V0 = 54.5, K0 = 17.2,Kprime = 5.89,n_atoms_per_fu = 2, func_form='Vinet',thermal_func_form = 'alpha K_T', thermal_params = {'alpha K_T': 0.00224})
        # Tateno 2019, using Sokolova Pt scale, 2 ways of parameterizing
        EOS2load = EOS_class(name = 'KCl-B2',V0 = 54.5, K0 = 18.3,Kprime = 5.6,n_atoms_per_fu = 2, func_form='Vinet',gamma0 = 2.3, q = 0.8)
        EOS2load = EOS_class(name = 'KCl-B2',V0 = 54.5, K0 = 18.3,Kprime = 5.6,n_atoms_per_fu = 2, func_form='Vinet',thermal_func_form = 'alpha K_T', thermal_params = {'alpha K_T': 0.0037})
        # Tateno 2019, using Holmes Pt scale, 2 ways of parameterizing
        EOS2load = EOS_class(name = 'KCl-B2',V0 = 54.5, K0 = 17.4,Kprime = 5.77,n_atoms_per_fu = 2, func_form='Vinet',gamma0 = 1.8, q = 0.7)
        # EOS2load = EOS_class(name = 'KCl-B2',V0 = 54.5, K0 = 17.4,Kprime = 5.77,n_atoms_per_fu = 2, func_form='Vinet',thermal_func_form = 'alpha K_T', thermal_params = {'alpha K_T': 0.0033})
    if name == 'KBr-B1':
        # Dewaele 2012 Tabl III "This work, RV EOS"
        EOS2load = EOS_class(name = 'KBr-B2',V0 = 71.89, K0 = 14.2,Kprime = 5.5,n_atoms_per_fu = 2, func_form='Vinet')
    if name == 'KBr-B2' or name == 'KBr':
        # From Nakatsuka 2006, with thermal EOS copied from Tateno KCl
       # EOS2load = EOS_class(name = 'KBr-B2',V0 = 61.44, K0 = 22,Kprime = 4,n_atoms_per_fu = 2, func_form='BM3',gamma0 = 1.8, q = 0.7)
        # Dewaele 2012 Tabl III "This work, RV EOS"
        EOS2load = EOS_class(name = 'KBr-B2',V0 = 63.4, K0 = 14.9,Kprime = 5.81,n_atoms_per_fu = 2, func_form='Vinet',thermal_func_form = 'alpha K_T', thermal_params = {'alpha K_T': 0.00222})
    if name == 'NaCl-B2' or name == 'NaCl':
        # jcpds based on NaCl B2 from Fei, private communication
        EOS2load = EOS_class(name=name,V0 = 3.458**3, K0 = 30.69, Kprime = 4.33, n_atoms_per_fu = 2)
    # if name == 'NaCl-B1':
    #     EOS2load = EOS_class(name=name,V0 = 5.6402**3, K0 = 23.88, Kprime = 5.2, n = 4)
    #   #  print('Error from B1 NaCl a = 5.6402, n = 4?????')
    if name == 'Ar':
        # jcpds Argon FCC (made by Shim, EOS from Finger et al and Ross et al) 
        # Note: Ross et al reached 80 or 90 GPa; data agree with Dewaele et al. 2021 SciRep
        EOS2load = EOS_class(name=name,V0 = 5.5128**3, K0 = 1.95, Kprime = 7.07, n_fu_per_V = 4)
    if name == 'MgO':
        # Speziale 2001 abstract
        EOS2load = EOS_class(name=name,V0=74.7, K0 = 160.2, Kprime = 3.99, n_fu_per_V = 4, n_atoms_per_fu = 2) #BM3
    if name == 'aSiO2':
        #Petitgerard 2017 polynomial below 60 GPa, BM3 above 60 GPa.
        V0_cc_per_g = 1/3.95 #From HP2 fit on Page 4 of Petitgerard
        mol_mass = 60.1 #g/cc
        V0_per_fu = V0_cc_per_g * mol_mass/NA * 1e24 # A^3
        EOS2load = EOS_class(name=name,V0 = V0_per_fu, K0 = 183.3, Kprime = 5, n_atoms_per_fu = 3)
        #Note: V0 in cm^3/g
    if name == 'Re':
        # Dubrovinsky text
        V0_cc_per_mole = 3.393
        # mol_mass = 186
        V0_per_fu = V0_cc_per_mole/NA * 1e24 #A^3
        EOS2load = EOS_class(name=name,V0 = V0_per_fu, K0 = 489, Kprime = 3.2, n_fu_per_V = 2)
    if name == 'diamond':
        # Occeli EOS to 140 GPa. Vinet form
        V0_cc_per_mole = 3.4170
        V0_per_fu = V0_cc_per_mole/NA*1e24 #A^3
        EOS2load = EOS_class(name=name,V0=V0_per_fu,K0 = 446, Kprime = 3.0, n_fu_per_V = 4,func_form='Vinet') 
    if name == 'FeO':
        # Fischer 2011 Table 1
        V0_cc_per_mole = 12.256
        V0_per_fu = V0_cc_per_mole/NA*1e24 #A^3
        EOS2load = EOS_class(name=name,V0=V0_per_fu,K0 = 149.4, Kprime = 3.6, n_fu_per_V = 4, n_atoms_per_fu = 2) 

    return(EOS2load)

if __name__ == "__main__":
    if 0:
        EOS = load_EOS('fcc-Fe')
        # Examples from Komabayashi Table 1
        T = 300; V = 40.563 #A3/unit cell
        T = 1309; V = 41.191
        T = 2318; V = 37.893
        print('P:', total_pressure(EOS,V,T))
    if 1:
        EOS = load_EOS('hcp-Fe')
        # Test 108 to 124 GPa compression
        T = 300; V = np.r_[16.6:16.0:-0.1] #A3/unit cell
        T = 300; V = (np.r_[2.55:2.53:-0.002])**3 #A3/unit cell
        T = 300; V = (np.r_[2.55,2.53])**3 #A3/unit cell
        print('P:', total_pressure(EOS,V,T))
