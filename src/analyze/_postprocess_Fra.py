
import matplotlib.pyplot as plt
import numpy as np

from ._process_functions_general import filter_timeseries, rainbow4plotting

def plot_Fra_1(fileI,processed_data,processingOptions):
    plt.figure()
    print("\n ######## Hey Fra, ############")
    print(" This is Zack writing to you from a new function, `plot_Fra_1', located in src/analyze/_postprocess_Fra.py")
    print('Inside this function, you can take advantage of `processed_data`, a list of the processed results from whatever `analyze_TR` file you are using.')
    print('\n For example, processed_data[0], contains the following:')
    print(processed_data[0].__dict__.keys())
    print('\n Looking deeper... processed_data[0].Right contains the following:')
    print(processed_data[0].Right.__dict__.keys())
    print('\n Looking deeper...processed_data[0].Right.T1color =',processed_data[0].Right.T1color)
    print('\n Now let us replot dTdt vs T for process_data[0].Right...')
    plt.figure()
    for aa in processed_data:
        plt.plot(aa.Right.T1color,aa.Right.dTdt)
    plt.xlabel('Temperature (K)')
    plt.ylabel('dTdt (K/s)')
    f2save = 'Fra_plot1.pdf'
    plt.savefig(fileI.folder+f2save)
    print('Okay, it is all done in!')
    print('Saved',f2save)
    return()

def plot_Fra_2(fileI,processed_data,processingOptions):
    print(processed_data[0].Left.dTdt_f)
    #quit()
    a = processed_data[0].Right.T_Wlamp
    print(a)
    print('\n And now we are running `plot_Fra_2`. ')
  
    print(processed_data[0].__dict__)
	#print('It does nothing. So sad :(')
	#print('######### Goodbye Fra !! ####### ')
	#return()
    time=processed_data[0].Right.time
    dTdt = np.array(processed_data[0].Right.dTdt_f)
    dTdt2 = np.gradient(dTdt)/np.gradient(time)
    n2smooth = processed_data[0].Right.n2smooth
    Temp = processed_data[0].Right.T1color
    # bb = dTdt[1:]
    # bb2 = dTdt[:-1]
    # dTdt2 = (bb2-bb)/(time[1] - time[0])
    plt.figure()
    plt.plot(Temp,dTdt2)
    plt.plot([Temp[0],Temp[-1]],[0,0])
    #plt.plot([time[0],time[-1]],[0,0])
    plt.xlabel ('Temperature')
    plt.ylabel ('dT**2/dt**2')
    f3save = 'figure_test.pdf'
    dTdt2_f = filter_timeseries(dTdt2,n2smooth,processingOptions.timeLimits.filter_type) #savgol needs odd numbers
    plt.figure()
    #plt.plot(time,dTdt2_f)
    plt.plot(Temp,dTdt2_f)
    plt.plot([Temp[0],Temp[-1]],[0,0])
    #plt.plot([time=[0],time[-1]],[0,0])
    plt.xlabel ('T')
    plt.ylabel ('dT**2/dt**2')
    f3save = 'figure_test_f.pdf'
    plt.savefig(fileI.folder+f3save)
    #temperature of this minus the previous one divided by t. 
    return()