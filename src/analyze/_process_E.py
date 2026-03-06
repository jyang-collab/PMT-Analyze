"""
Created on Mon Nov  1 16:40:40 2021

@author: Zack Geballe

The main processing code for analyzing electrical data
- voltage
- current
- resistance
- resistivity
- Joule heating power
- Joule heating energy
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec #for subplots
import csv
from scipy import signal
from os.path import exists
import copy 
from scipy.interpolate import interp1d

from ._process_Picoscope_functions import loadPicoScopeDataJSON, PicoScopeFileOptions
from ._process_functions_general import JouleHeatingProcessingOptions, sampleInfo, fileInfo, timeLimitOptions, filter_timeseries
from ._process_E_functions import *

def plot_Electrical(dataset_all, pOpts, E_gsFigs):
    
    fileI = dataset_all.fileI
    dataSet = dataset_all.Electrical
    metadata = dataset_all.metadata
    tScale = pOpts.timeLimits.timescale4plot

    def useAxes(gsFig2use):
        plt.figure(gsFig2use.figN)
        return(gsFig2use,0)
    
    dataSet.folder = fileI.folder
    dataSet.fname = '%s_Electrical.json' % (fileI.fnameRaw)
    jDataMain = loadPicoScopeDataJSON(dataSet.folder,dataSet.fname)
    if fileI.metadata_by_hand == []:
        # After September 1, 2022
        dataSet.attenuation_dB[2] = metadata.attenuation_Iprobe_dB
        PearsonProbeModelNumber = metadata.PearsonProbeModelNumber
    else: # Before September 2022 
        dataSet.attenuation_dB[2] = jDataMain.attenuation_Iprobe_dB
        PearsonProbeModelNumber = jDataMain.PearsonProbeModelNumber
    dataSet.fname_for_Vlow = '%s_afh_Electrical.json' % (fileI.fnameRaw)
    jDataSets = [jDataMain]
    if exists(dataSet.folder+dataSet.fname_for_Vlow):
        Vlow_Boolean = True
        jDataSets.append(loadPicoScopeDataJSON(dataSet.folder,dataSet.fname_for_Vlow))

        
    if PearsonProbeModelNumber == 4100:
        VbyI = 1
    elif PearsonProbeModelNumber == 411:
        VbyI = 0.1
        PP_delay_time = 100e-9 #This delay is measured during 5 us pulses on 100 mOhm dummy. V+,V- are shifted w/r/t I by 100 ns.
        PP_delay_time = 0#Zero delay looks much better for 2022-9-15 TheRhombus data set.
        # PP_delay_time = 2e-6 # 2 us delay is required to make eliminate hysteresis in 50 us R-T curves. 
    else:
        raise Exception('Must add code for new Pearson Probe.')
        VbyI = 0.1
        
    i_jData = 0
    for jData in jDataSets:
        ''' Raw voltages'''
        if pOpts.E.plotRaw and i_jData==0:
            plt.figure(E_gsFigs["raw"].figN)
            ax0 = E_gsFigs["raw"].axes[0]
            plt.gcf().sca(ax0)
            if pOpts.E.plotCh4:
                nCh = 4
            else:
                nCh = 3
            for i,ChV in zip(range(nCh),jData.VrepAvg):
                if i == 0:                        
                    ll, = ax0.plot(jData.time*1e6,ChV,label='%.1f V' % jData.Vbank)    
                else:
                    plt.plot(jData.time*1e6, ChV, color=ll.get_color())
            plt.xlabel('Time ($\mu$s)')
            plt.ylabel('Voltage (V)')
            plt.suptitle('Raw Electrical, %s, %s GPa' %(pOpts.sample.material, pOpts.sample.pressure))
            handles, labels = ax0.get_legend_handles_labels()
            ax0.legend(reversed(handles), reversed(labels), loc='upper right')

        ''' I and V'''
        if dataSet.switch_Vplus_Vminus_Boolean:
            i4plus_minus = [1,0]
        else:
            i4plus_minus = [0,1]
        Vplus = jData.VrepAvg[i4plus_minus[0]]*10**(dataSet.attenuation_dB[i4plus_minus[0]]/20)
        Vminus = jData.VrepAvg[i4plus_minus[1]]*10**(dataSet.attenuation_dB[i4plus_minus[1]]/20)
        VV = Vplus-Vminus

        II = jData.VrepAvg[2]/VbyI * 10**(dataSet.attenuation_dB[2]/20)
        ff = interp1d(jData.time, copy.copy(II),fill_value='extrapolate')
        II = ff(jData.time+PP_delay_time)
        a, b = pOpts.timeLimits.t_limits4resistance
        a, b = dataSet.timeRange2analyze
        # if dataSet.timeRange2analyze[0]  < a or b < dataSet.timeRange2analyze[1]:
        #     Exception('Must change pOpts.timeLimits.t_limits4resistance or dataSet.timeRange2analyze')
        ii = np.where((a < jData.time) & (jData.time < b))[0]
        n2smooth = int(dataSet.t2smooth/(jData.timeIntervalns*1e-9)/2)*2+1
        #print('n2smooth',n2smooth)
#        if n2smooth < len(ii):
        IIf = filter_timeseries(II[ii],n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
        VVf = filter_timeseries(VV[ii],n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
        # else:
        #     IIf = II[ii]
        #     VVf = VV[ii]
        #     print('WARNING: not smoothing because timeRange2analyze is shorter than t2smooth.')
        ttf = jData.time[ii]
        RRf = VVf/IIf
        rho = RRf*pOpts.sample.AbyL_for_resisitivty
        pp = VV*II
        ppf = filter_timeseries(pp,n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
        eef = np.zeros(np.shape(ppf))
        for i in np.r_[1:len(ppf)]: 
            eef[i] = eef[i-1] + 0.5*(ppf[i]+ppf[i-1])*(jData.time[i]-jData.time[i-1]) #Joules
        
        # Option to filter II, Vplus, Vminus, VV over entire time range for saving in _processed.json
        if pOpts.E.filter_I_and_V_Boolean:
            II = filter_timeseries(II,n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
            Vplus = filter_timeseries(Vplus,n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
            Vminus = filter_timeseries(Vminus,n2smooth,pOpts.timeLimits.filter_type) #smooth intensities
            VV = Vplus-Vminus

        '''Carry processed data back to parent routine'''
        if i_jData == 0:
            dataSet.tIndices4Vf = ii
            dataSet.n2smooth = n2smooth
            dataSet.raw = jData.VrepAvg
            dataSet.time = jData.time
            dataSet.VV = VV
            dataSet.II = II
            dataSet.Vplus = Vplus
            dataSet.Vminus = Vminus
            dataSet.VVf = VVf
            dataSet.IIf = IIf
            dataSet.ttf = ttf
            dataSet.RRf = RRf
            dataSet.ppf = ppf
            dataSet.eef = eef

            text4title = 'I & V, %s, %s GPa' %(pOpts.sample.material, pOpts.sample.pressure)
            gsFig2use, iAx0 = useAxes(E_gsFigs["IV"])
            plt.figure(gsFig2use.figN)
            ax0 = plt.gcf().sca(gsFig2use.axes[iAx0])    
            plt.plot(jData.time*1e6,II,color = [0.7, 0.7, 0.7],zorder = -40)#,'k')
            ll, = ax0.plot(ttf*1e6,IIf,'-')
            plt.ylabel('Current (A)')
            plt.xlabel('Time ($\mu$s)')
            tlim = pOpts.timeLimits.t_limits4plot
           # plt.xlim([t/tScale if t!=None else t for t in tlim])
            if pOpts.E.sequenceOfPDFsBoolean:
                plt.ylim(pOpts.E.Ilimits4sequence)
            if pOpts.E.timeLimits != []:
                plt.xlim(np.array(pOpts.E.timeLimits)*1e6)
            
            plt.gcf().sca(gsFig2use.axes[iAx0+1])    
            plt.plot(jData.time*1e6,VV,color = [0.7, 0.7, 0.7],zorder = -40)#,'k')
            plt.plot(ttf*1e6,VVf,'-')
            plt.ylabel('Voltage (V)')
            plt.xlabel('Time ($\mu$s)')
           # plt.xlim([t/tScale if t!=None else t for t in tlim])
            if pOpts.E.sequenceOfPDFsBoolean:
                plt.ylim(pOpts.E.Vlimits4sequence)
            if pOpts.E.timeLimits != []:
                plt.xlim(np.array(pOpts.E.timeLimits)*1e6)
            plt.suptitle(text4title)
            
            if pOpts.E.plotResistancePower:
                text4title = 'R, %s, %s GPa' %(pOpts.sample.material, pOpts.sample.pressure)
                gsFig2use, iAx0 = useAxes(E_gsFigs["Rp"])
                plt.figure(gsFig2use.figN)
                plt.gcf().sca(gsFig2use.axes[iAx0])
                plt.plot(ttf*1e6,RRf,'-')
                plt.ylabel('Resistance ($\Omega$)')
                plt.xlabel('Time ($\mu$s)')
                if pOpts.E.Rlimits != []:
                    plt.ylim(pOpts.E.Rlimits)
                if pOpts.E.timeLimits != []:
                    plt.xlim(np.array(pOpts.E.timeLimits)*1e6)
                plt.suptitle(text4title)
                plt.gcf().sca(gsFig2use.axes[iAx0+1])    
                plt.plot(jData.time*1e6,pp,color = [0.7, 0.7, 0.7],zorder = -40)#,'k')
                plt.plot(jData.time*1e6,ppf,'-')
                plt.ylabel('Power (W)')
                plt.xlabel('Time ($\mu$s)')
                if pOpts.E.timeLimits != []:
                    plt.xlim(np.array(pOpts.E.timeLimits)*1e6)
                
            if pOpts.E.plotPowerEnergy:
                text4title = 'p and E, %s, %s GPa' %(pOpts.sample.material, pOpts.sample.pressure)
                gsFig2use, iAx0 = useAxes(E_gsFigs["pE"])
                plt.figure(gsFig2use.figN)
                plt.gcf().sca(gsFig2use.axes[iAx0])    
                plt.plot(jData.time*1e6,pp,color = [0.7, 0.7, 0.7],zorder = -40)#,'k')
                plt.plot(jData.time*1e6,ppf,'-')
                plt.ylabel('Power (W)')
                plt.xlabel('Time ($\mu$s)')
                if pOpts.E.timeLimits != []:
                    plt.xlim(np.array(pOpts.E.timeLimits)*1e6)
             #   plt.xlim([t/tScale if t!=None else t for t in tlim]) 
                plt.suptitle(text4title)
                plt.gcf().sca(gsFig2use.axes[iAx0+1])    
                plt.plot(jData.time*1e6,eef*1e6,'-')
                plt.ylabel('Energy ($\mu$J)')
                plt.xlabel('Time ($\mu$s)')      
                if pOpts.E.timeLimits != []:
                    plt.xlim(np.array(pOpts.E.timeLimits)*1e6)
        else:
            dataSet.R_lowV = np.mean(RRf)
            dataSet.dR_lowV = np.std(RRf)
            
            if pOpts.E.plotResistancePower:
                gsFig2use, iAx0 = useAxes(E_gsFigs["Rp"])
                plt.figure(gsFig2use.figN)
                plt.gcf().sca(gsFig2use.axes[iAx0])
                plt.errorbar(0, dataSet.R_lowV, yerr=dataSet.dR_lowV, color=ll.get_color(), fmt='*')
                a = pOpts.sample.R_Keithley
                if a != 0:
                    plt.plot(0,a,color=ll.get_color(),marker='.')
                
        i_jData += 1

    return()

if __name__ == "__main__":
    processingOptions= JouleHeatingProcessingOptions(
        timeLimits = timeLimitOptions(
            t_limits4resistance = [0.3e-6, 10.5e-6],
            t_limits4plot = [-2e-6, 22e-6]),
        processPMT_Boolean = False,
        processE_Boolean = True,
        E = E_options(plotResistancePower=True,
                      plotPowerEnergy=True),
        )

    baseFolder = '/Users/Zack_user/'
    dataFolder = baseFolder + '/Google Drive/Data/Pulsed_resistive_heating/Data/Fe/'
    dataFolder = "G:\Shared drives\PMT Temperature Table\outputs\\LED\\"
    dataFolder = "/Volumes/GoogleDrive/Shared drives/PMT Temperature Table/outputs/LED/"

    processingOptions.sample = sampleInfo(DAC_name = 'LED') 
    ss = processingOptions.sample

    OneDataSet = PicoScopeFileOptions( fileI = fileInfo(ss, dataFolder, file_number = 2, date = '2021-12-10'),
                           LeftPMTBoolean = False,
                           RightPMTBoolean = False, 
                           Electrical = ElectricalFile(timeRange2analyze = [0.5e-6, 10e-6], t2smooth = 0.5e-6))
    # ############# CALIBRATIONS ########
    # ## Radiance ###
    
    # T_Ribbon_PS16 = 2730
    # T_Ribbon_PS16 = 2692
    # WR = PMTempFile(dataFolder,"2021-12-10_LED_001_RightPMT.json",side='Right',calibration_temperature=3000,calibration_emissivity = 0.5)
    # WL = PMTempFile(dataFolder,"data.json",side='Left',calibration_temperature=3000,calibration_emissivity = 0.5)

    # ## Wavelength ####
    # wvR = [[0, 6],[9.57913988e-07, 4.43207416e-07]] 
    # wvL = [[0, 7],[500e-9, 900e-9]]

    # calibrations = bothSideCalibrations(
    #     R = PMTempCalibrations(WlampFileOptions = WR, wvCal2interp=wvR,channels = np.r_[0:8], WlampTime2use = [2e-6,8e-6]),
    #     L = PMTempCalibrations(WlampFileOptions= WL, wvCal2interp=wvR,channels = np.r_[0:8]))

    E_axes = initialize_Electrical_gsFigs(processingOptions.E)
    plot_Electrical(OneDataSet.fileI, OneDataSet.Electrical, processingOptions,E_axes)
    plt.show()
    plt.close('all')
