import numpy as np
from scipy.interpolate import interp1d
import pdb

from .load_EOS_Tables import NaCl_B1_300K_Brown
from ._jcpds import jcpds

def Debye(xs,n):
    D = []
    for x in xs:
        t = np.linspace(0.01, x, 100)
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
    if EOS.thermal_func_form == 'MGD':
        return(MGD_Pth(EOS,V,T))
    elif EOS.thermal_func_form == 'Anderson-McHardy':
        return(Anderson_McHardy_Pth(EOS,V,T))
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
    elif EOS.thermal_func_form == 'Dewaele':
        return(MGD_Pth(EOS,V,T) + Dewaele_P_elec_mag(EOS,V,T)) 
    else:
        raise Exception('thermal func form not MGD, Anderson-McHardy, Dorogokupets, or Dewaele.')

def MGD_Pth(EOS,V,T):
    kB = 1.38e-23 #J/atom/K
    gamma = EOS.gamma0*(V/EOS.V0)**EOS.q    
    theta = EOS.theta0*np.exp((EOS.gamma0-gamma)/EOS.q)    
    x = theta/T
    D = Debye(x,3)
    Eth_T = 3.*EOS.n*kB*D*T # atoms/unit cell * J/atom/K * K = J/unit cell
    xref = theta/EOS.Tref
    Eth_Tref = 3*EOS.n*kB*EOS.Tref*Debye(xref,3)
    Pth = gamma/(V*1e-30)*(Eth_T-Eth_Tref) * 1e-9 # J/unit cell/(m^3/unit cell)* 1 GPa/10^9 Pa = GPa
    if 0:
        print('D is '+str(D))
        print('Eth is ' + str(Eth_T)+ ' J/unit cell')
        print('Eth ref is ' + str(Eth_Tref))
        print('Pth is ' + str(Pth) + ' GPa')
    return(Pth)

def Anderson_McHardy_Pth(EOS,V,T):
    deltaT = T-EOS.Tref
    alpha_T = EOS.alpha0 + EOS.d_alpha_dt * deltaT
    K0_T = EOS.K0 + EOS.dk0dt * deltaT
    return(alpha_T*K0_T*deltaT)

def Einstein_thermal(EOS,V,T):
    kB = 1.38e-23 #J/atom/K
    # Note1: Dorokupets texts keeps gamma_inf, but Table 1 shows gamma_inf = 0 for all Fe phases 
    # Note2: we use 'q' instead of 'beta' for consistency with MGD_Pth
    x = V/EOS.V0 # defined after eqn 16
    gamma = EOS.gamma0 * x**EOS.q # eqn 13 with gamma_inf = 0 
    # print('gamma_th[0]',gamma[0])
    theta = EOS.theta0 * np.exp(EOS.gamma0/EOS.q * (1-x**EOS.q)) #eqn 15 with gamma_inf = 0
    difference = 1/(np.exp(theta/T) - 1) - 1/(np.exp(theta/EOS.Tref)-1)
    Pth = 3*EOS.n*kB*gamma/(V*1e-30) * theta * difference *1e-9# GPa eqn 10 with n = 1 (number of atoms per f.u., gas constant in atomic units (i.e. kB)) 
    Tstar = theta/T
    Cv = 3*kB*Tstar**2*np.exp(Tstar)/(np.exp(Tstar)-1)**2 # J/atom/K
    dPdTv = gamma/(V/EOS.n*1e-30)*Cv #Pa   
    return(Pth,Cv,dPdTv)

def Dorogokupets_electronic(EOS,V,T):
    kB = 1.38e-23 #J/atom/K
    x = V/EOS.V0
    ee = EOS.e0 * x**EOS.g #1/K
    difference = np.array(T)**2-EOS.Tref**2
    P_e = 3/2*EOS.n*kB*ee*EOS.g/(V*1e-30) * difference *1e-9 #GPa. Eqn 17
    Cv_e = 3*kB*ee*T #J/atom/K
    dPdTv_e = EOS.g*Cv_e/(V/EOS.n*1e-30) #Pa/K
    return(P_e,Cv_e,dPdTv_e)

def Dewaele_P_elec_mag(EOS,V,T):
    kB = 1.38e-23 #J/atom/K .
    x = V/EOS.V0
    V_M3perATOM = V/EOS.n*1e-30  #m^3/atom
    prefactor_mag  = 3*kB/(2*V_M3perATOM ) * EOS.m * EOS.a0 * x**EOS.m * 1e-9 #GPa/K^2
    prefactor_elec = 3*kB/(2*V_M3perATOM ) * EOS.g * EOS.e0 * x**EOS.g * 1e-9 #GPa/K^2
    difference = np.array(T)**2 - EOS.Tref**2
    Pth = (prefactor_elec+prefactor_mag)*difference
    return(Pth)

def AndersonGruneisen_alpha(EOS,V):
    eta = V/EOS.V0
    # print('eta =',eta)
    return(EOS.alpha0*np.exp(-EOS.delta0/EOS.kappa*(1-eta**EOS.kappa)))

def total_pressure(EOS,V,T):
    if EOS.thermal_func_form == 'Anderson-Gruneisen':
        alpha = AndersonGruneisen_alpha(EOS,V)
        # print('alpha =',alpha)
        # pdb.set_trace()
        V /= (1 + alpha*(T-EOS.Tref))
    else: # WEIRD that I need this for _XRD_functions.py
        V /= [1]
    P = BM3orVinet(EOS,V)
    if EOS.thermal_func_form in ['MGD', 'Anderson-McHardy','Dorogokupets','Dewaele']:
        P = P + Additive_Pth(EOS,V,T)
        # pdb.set_trace()
    return(P)

def total_Gruneisen(EOS,V,T):
    if EOS.thermal_func_form == 'Dorogokupets':
        Cv = total_Cv(EOS,V,T) # J/atom/K
      #  print('Cv = %.1E J/atom/K = %i J/mol/K'% (Cv, Cv*6.022e23))
        dPdTv = total_dPdTv(EOS,V,T) #Pa/K
        gamma = V/EOS.n*1e-30/Cv * dPdTv #m3/atom
    elif EOS.thermal_func_form =='MGD':
        gamma =  EOS.gamma0 * (V/EOS.V0)**EOS.q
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

class EOS_class:
    def __init__(self, V0 = 10, K0 = 200, Kprime = 4, gamma0 = 2, gamma_inf = 0,
        theta0 = 200, q = 1, n = 1, 
        Tref = 300, func_form = 'BM3',thermal_func_form = 'MGD',
        alpha0 = 1e-5, delta0 = 6, kappa = 1.4,
        a0 = 0, m = 1, e0 = 1e-4,g = 1, 
        c_by_a = 1.633, jcpds = None):
        if jcpds == None:
            self.V0 = V0 #Angstroms^3 per unit cell
            self.K0 = K0
            self.Kprime = Kprime
            self.gamma0 = gamma0
            self.gamma_inf = gamma_inf
            self.theta0 = theta0
            self.q = q
            self.n = n #atoms per unit cell
            self.Tref = Tref
            ffs = ['BM3','Vinet']
            if not(func_form in ffs):
                raise Exception('func_form must be one of', ffs)
            self.func_form = func_form
            tffs = ['MGD','Anderson-Gruneisen','Anderson-McHardy','Dorogokupets','Dewaele']
            if not(thermal_func_form in tffs):
                raise Exception('thermal_func_from must be one of', tffs)
            self.thermal_func_form = thermal_func_form    
            self.alpha0 = alpha0
            self.delta0 = delta0
            self.kappa = kappa
            self.a0 = a0
            self.m = m
            self.e0 = e0
            self.g = g
            self.c_by_a = c_by_a
        else:   
            self.V0 = jcpds.v0
            self.K0 = jcpds.k0
            self.Kprime = jcpds.k0p0 
            self.n = n 
            self.Tref = 298 
            self.func_form = 'BM3'
            self.thermal_func_form = 'Anderson-McHardy'
            self.alpha0 = jcpds.alpha_t0
            self.c_by_a = jcpds.c0/jcpds.a0 
            self.d_alpha_dt = jcpds.d_alpha_dt
            self.dk0dt = jcpds.dk0dt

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
    # print('bcc Fe V0 per fu = %.2f A^3' % (VV[0]))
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

def load_P_VperFU_by_EOS(name, Pmin=0, Pmax = 400, max_VbyV0 = 1, min_VbyV0=1/3, nPoints = 3000, print_log = True):
    EOS = load_EOS(name)
    if print_log: print('EOS', EOS)
    VV = np.linspace(EOS.V0*max_VbyV0, EOS.V0*min_VbyV0, nPoints) #A^3/unit cell
    PP = BM3orVinet(EOS,VV)
    iMin = np.argmin(np.abs(PP-Pmin))
    iMax = np.argmin(np.abs(PP-Pmax))
    if print_log: print('%s V0 per fu = %.2f A^3' % (name, EOS.V0/EOS.n))
    return(PP[iMin:iMax],VV[iMin:iMax]/EOS.n)

def EOS_from_McHardy_JCPDS(name):
    folder = '../../EOS_and_XRD/McHardy_2023_JCPDS_SM/'
    if name == 'hcp-Fe':
        fname = 'Fe_hcp_thermal_Edi_2023.jcpds'
        n = 2
    jj = jcpds()
    jj.load_file(folder+fname)
    EOS = EOS_class(n=n, jcpds = jj)
    return(EOS)

class EOS_table:
    '''
    This class loads P-V numerical functions that inclue phase transitions (if there is one)
    It uses 2000 points from V/V0 = 1 to 0.4 (or smaller for argon)
    '''
    def __init__(self, material,min_VbyV0 = None,print_log = True):
        if material == 'ruby': material = 'Al2O3'
        if min_VbyV0 == None:
            if material == 'Ar':
                min_VbyV0 = 0.1
            else:
                min_VbyV0 = 0.4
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
            P_trans = 2 #GPa
            PP_B1, VV_B1 = load_P_VperFU_by_EOS('KCl-B1',Pmax=P_trans,min_VbyV0=min_VbyV0,print_log=print_log)
            PP_B2, VV_B2 = load_P_VperFU_by_EOS('KCl-B2',Pmin=P_trans,min_VbyV0=min_VbyV0,print_log=print_log)
            PP = np.r_[PP_B1,PP_B2]
            VV = np.r_[VV_B1,VV_B2]
            self.g_per_mol_fu = 39.0983 + 35.453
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

#Note hexagonal calculation 
# c_by_a = 1.6
# a = V0*2/np.sqrt(3)/c_by_a)**(1/3)
# c = c_by_a * a
def isentrope(EOS,P_ref,T_ref,V_max_by_V_ref = 1.4):
    if not(EOS.thermal_func_form in ['MGD','Dorogokupets','Dewaele']):
        raise Exception('isentrope not calculated for %s thermal functional form' % EOS.thermal_func_form)

    # Find V_ref
    min_VbyV0 = 1/2
    nPoints = 1000
    VV = np.linspace(EOS.V0, EOS.V0*min_VbyV0, nPoints) #A^3/unit cell 
    PP = total_pressure(EOS,VV,T_ref)
    f = interp1d(PP,VV)
    V_ref = f(P_ref)

    # # Calculate thermal Gruneisen parameter along an adiabat
    # gamma_th = total_Gruneisen(EOS,V2plot)
    # if 0:#EOS.thermal_func_form == 'MGD':
    #     gamma_th = EOS.gamma0 * (V2plot/EOS.V0)**EOS.q
    # else:
    #     alpha = 
    # print('gamma_th[0]',gamma_th[0])
    # pdb.set_trace()
    # quit()
    # Integrate temperature along adiabat
    V2plot = np.linspace(V_ref,V_ref*V_max_by_V_ref,100)
    if 1:
        TT_S = [T_ref]
        for ii in np.r_[1:len(V2plot)]:
            a = V2plot[ii]; b = V2plot[ii-1] 
            vv = ((a+b)/2)
            dlogV = (a-b)/vv
            gg = total_Gruneisen(EOS,vv,TT_S[-1])
            print('gamma = %.2f' % gg)
            TT_S.append(TT_S[-1]*(1-gg*dlogV))
    # else: # Integrate using eqn 3 of Li et al. 2020
    #     a = gamma_th/V2plot
    #     integrand = (a[1:]+a[:-1])/2
    #     dV = V2plot[1]-V2plot[0]
    #     integral = [0]
    #     for i in integrand:
    #         integral.append(integral[-1]-i*dV)
    #     TT_S = T_ref*np.exp(integral)
    PP_S = total_pressure(EOS,V2plot,TT_S)
    return(PP_S,TT_S)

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
    EOS2load = []
    if name == 'Pt': 
        #Fei
        EOS2load = EOS_class(V0 = 60.38, K0 = 277, Kprime = 4.95, gamma0 = 2.72, theta0 = 240, q = 0.5, n = 4, func_form = 'BM3')
        # Matsui
        EOS2load = EOS_class(V0 = 60.38, K0 = 273, Kprime = 5.20, gamma0 = 2.70, theta0 = 230, q = 1.10, n = 4, func_form = 'Vinet')
    if name == 'hcp-Fe' or name == 'Fe':
        # Fei 2016
        EOS2load = EOS_class(V0 = 11.09*2, K0 = 191, Kprime = 4.5,n = 2,c_by_a = 1.6)
        # EOS2load = EOS_class(V0 = 22.7, K0 = 172.7, Kprime = 4.79,  # Yikes extra term for electronic and anharmonic thermal pressure is another integral...too annoying to code up and debug!
        # Dewaele 2006
        EOS2load = EOS_class(V0 = 11.214*2,n=2, K0 = 163.4, Kprime = 5.38, gamma0 = 1.875, gamma_inf = 1.305, a0 = 3.7e-5, m = 1.87,  e0 = 1.95e-4, g = 1.339, func_form = 'Vinet', thermal_func_form = 'Dewaele', c_by_a = 1.6)
        EOS2load = Komabayashi_2014_EOS('hcp')
        # EOS2load = EOS_from_McHardy_JCPDS(name)
        # Dorogokupets thermal EOS
        EOS2load = EOS_class(V0 = 6.8175*1e24/NA * 2, n = 2, K0 = 148.0, Kprime = 5.86, gamma0 = 2.2, theta0 = 227, q = 0.01, e0 = 126e-6, g = -0.83,  func_form = 'Vinet', thermal_func_form='Dorogokupets')
        EOS2load = load_EOS('hcp-Fe-Miozzi')
    if name == 'hcp-Fe-Miozzi':
        #Miozzi 2020 text "preferred"
        EOS2load = EOS_class(V0 = 22.81, K0 = 129, Kprime = 6.24, gamma0 = 1.11, q = 0.3, theta0 = 420, n = 2, c_by_a = 1.6)
        # Miozzi 2020 Table alternatives
        # EOS2load = EOS_class(V0 = 22.80, K0 = 129, Kprime = 6.2, gamma0 = 1.11, theta0 = 420, q = 0.3, n = 2,c_by_a = 1.6)
        # EOS2load = EOS_class(V0 = 22.4527, K0 = 165, Kprime = 5.44, gamma0 = 1.11, theta0 = 420, q = 0.3, n = 2,c_by_a = 1.6)
        # EOS2load = EOS_class(V0 = 22.81, K0 = 125, Kprime = 6.5, func_form = 'Vinet', n = 2,c_by_a = 1.6)
        # Miozzi 2020 using Miozzi and Dewaele data, without estimated std for pressures
        # EOS2load = EOS_class(V0 = 22.57, K0 = 153, Kprime = 5.39, gamma0 = 1.09, theta0 = 420, q = 0.26, n = 2, c_by_a = 1.6)
    if name == 'fcc-Fe':
        # Komabayashi 2010 table 2, fcc
        V0_cm3_mol = 6.835 ; V0_A3_per_fu = V0_cm3_mol * 1e24 / NA; n = 4
        EOS2load = EOS_class(V0 = V0_A3_per_fu*4, K0 = 165.3, Kprime = 5.5, alpha0 = 6.4e-5, delta0 = 6.5, kappa = 1.4, thermal_func_form='Anderson-Gruneisen')
        EOS2load = Komabayashi_2014_EOS('fcc')
        # Tsujino 2013 - two options including MGD
        EOS2load = EOS_class(V0 = 49.026, n=4, K0=111.5, Kprime = 5.2, gamma0 = 2.28, theta0 = 340, q = -0.21, Tref = 1273)
    if name == 'liquid-Fe':
        EOS2load = Komabayashi_2014_EOS('liquid')
        # Dorogokupets
        EOS2load = EOS_class(V0 = 7.957*1e24/NA, n = 1, K0 = 83.7, Kprime = 5.97, gamma0 = 2.033, theta0 = 263, q = 1.168, e0 = 198e-6, g = 0.884,  func_form = 'Vinet', thermal_func_form='Dorogokupets')
    if name == 'FeS':
        EOS2load = load_EOS('hcp-Fe-Miozzi')
        print('WARNING: USING Fe EOS for FeS')
    if name == 'Al2O3':
        # Alumina from Sergey
        EOS2load = EOS_class(V0 = 22.064, K0 = 194, Kprime  = 5, n = 6)
        #Al2O3 Leonid from Sergey
        EOS2load = EOS_class(V0 = 22.064, K0 = 255, Kprime  = 5, n = 6)
        #Dewaele and Torrent 2013
        EOS2load = EOS_class(V0= 255.45,K0 = 254.1, Kprime= 4.00, n = 6, func_form='Vinet')
    if name == 'KCl-B1':
        #Walker 2002 Am Mineral
        V0_cc_per_mole = 37.50 #cc/mol
        V0_per_fu = V0_cc_per_mole/ NA *1e24 # A^3
        n = 4
        V0 = V0_per_fu*n
        EOS2load = EOS_class(V0 =V0, K0 = 17.7,Kprime = 5,n = n)
    if name == 'KCl-B2' or name == 'KCl': 
    # jcpds based on KCl B2 from Campbell and Heinz, 1991
        # EOS2load = EOS_class(V0 = 3.753**3, K0 = 28.7, Kprime = 4, n = 1)
        # Chidester 2021
        V0_cc_per_mole = 32.0
        V0_per_fu = V0_cc_per_mole/NA*1e24 #A^3
        EOS2load = EOS_class(V0 = V0_per_fu,K0 = 24,Kprime = 4.56,n = 1, gamma0 = 2.9, q = 1.0)
    if name == 'NaCl-B2' or name == 'NaCl':
        # jcpds based on NaCl B2 from Fei, private communication
        EOS2load = EOS_class(V0 = 3.458**3, K0 = 30.69, Kprime = 4.33, n = 1)
    # if name == 'NaCl-B1':
    #     EOS2load = EOS_class(V0 = 5.6402**3, K0 = 23.88, Kprime = 5.2, n = 4)
    #   #  print('Error from B1 NaCl a = 5.6402, n = 4?????')
    if name == 'Ar':
        # jcpds Argon FCC (made by Shim, EOS from Finger et al and Ross et al) 
        # Note: Ross et al reached 80 or 90 GPa; data agree with Dewaele et al. 2021 SciRep
        EOS2load = EOS_class(V0 = 5.5128**3, K0 = 1.95, Kprime = 7.07, n = 4)
    if name == 'MgO':
        # Speziale 2001 abstract
        EOS2load = EOS_class(V0=74.7, K0 = 160.2, Kprime = 3.99, n = 4) #BM3
    if name == 'aSiO2':
        #Petitgerard 2017 polynomial below 60 GPa, BM3 above 60 GPa.
        V0_cc_per_g = 1/3.95 #From HP2 fit on Page 4 of Petitgerard
        mol_mass = 60.1 #g/cc
        V0_per_fu = V0_cc_per_g * mol_mass/NA *1e24 # A^3
        EOS2load = EOS_class(V0 = V0_per_fu, K0 = 183.3, Kprime = 5, n = 1)
        #Note: V0 in cm^3/g
    if name == 'Re':
        # Dubrovinsky text
        V0_cc_per_mole = 3.393
        n = 2
        # mol_mass = 186
        V0_per_uc = V0_cc_per_mole/NA *1e24* n  #A^3
        EOS2load = EOS_class(V0 = V0_per_uc, K0 = 489, Kprime = 3.2, n = n)
    if name == 'diamond':
        # Occeli EOS to 140 GPa. Vinet form
        V0_cc_per_mole = 3.4170
        n = 8
        V0_per_uc = V0_cc_per_mole/NA*1e24 * n #A^3
        EOS2load = EOS_class(V0=V0_per_uc, K0 = 446, Kprime = 3.0, n = n,func_form='Vinet') 
    if name == 'FeO':
        # Fischer 2011 Table 1
        V0_cc_per_mole = 12.256
        n = 4
        V0_per_uc = V0_cc_per_mole/NA*1e24 * n  #A^3
        EOS2load = EOS_class(V0=V0_per_uc,K0 = 149.4, Kprime = 3.6, n = n) 
    if name == 'Ir':
        # Montseguro 2019, SciRep, experiments in He with Cu pressure calibrant, up to 140 GPa
        V0_per_uc = 56.48 #A^3 / fcc unit cell  
        EOS2load = EOS_class(V0 = V0_per_uc, K0 = 339, Kprime = 5.3, func_form='BM3', n =4)
        # Anzellini finds K0 = 360, Kprime = 6, but data only to 35 GPa

    return(EOS2load)

if __name__ == "__main__":
    EOS = load_EOS('fcc-Fe')
    # Examples from Komabayashi Table 1
    T = 300; V = 40.563 #A3/unit cell
    T = 1309; V = 41.191
    T = 2318; V = 37.893
    print('P:', total_pressure(EOS,V,T))