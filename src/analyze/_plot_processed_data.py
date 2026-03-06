
"""
Created on Mon, June 5, 2023

@author: Zack Geballe

Plotting of processed data, saved in JSON files.

""" 
import matplotlib.pyplot as plt
from matplotlib import cm
from matplotlib import colors as mpl_colors
import numpy as np
import pdb
from scipy import interpolate
import matplotlib.cm as color_maker
from cycler import cycler
import copy
import json
# plt.rc('text', usetex=True)

from ._postprocess_JouleHeating import load_processed_list
from ._process_PMT_functions import savePMTfigs
from ._process_functions_general import save_all_plots_as_one, r_300K_for_reduction,\
clear_folders_for_Zenodo, copy_files_to_Zenodo_folders
from ._process_Sequence import initialize_all_Figs, set_colors4plot
import sys
sys.path.insert(0, "../../../../Fe_melting/")
#from Fe_melt_curves_main_text import main_text_plot_options

import os
if os.path.exists('/Users/zgeballe/'):
    import sys
    sys.path.insert(0, "/Users/zgeballe/Google Drive/Shared drives/PMT Temperature Table/Fe_melting/")
    from fns_for_Fe_melt_curve import add_Geballe_Simon, make_Geballe_Simon_function,\
    add_Geballe_KCl, add_Geballe_KBr
    from shock_melting import load_shock_EOSs, plot_Cv_from_shock_EOS
    from Geballe_data import add_plateau_T_correction

class simplified_fileInfo():
    def __init__(self,folder,fnameSequence):
        self.folder = folder
        self.fnameSequence = fnameSequence

class simplified_dataset():
    def __init__(self,folder,fnameSequence):
        self.fileI = simplified_fileInfo(folder,fnameSequence)

def color_by_pressure(opts,P):
	if isinstance(opts,dict):
		color_scheme = opts["color_scheme"]
	else:
		color_scheme = opts.color_scheme
	# Choose plotting colors
		# "color_scheme":{'pressure_range':[40,140],
		# 'cm_key':'rainbow'},--> cm.rainbow((P-40)/(140-40))
	if color_scheme:
		cm_val = getattr(cm, color_scheme["cm_key"])
		PP4color = color_scheme["pressure_range"]
		print('WARNING: choosing pressure for color from comparison .py file')
		return(cm_val((P-PP4color[0])/(PP4color[1]-PP4color[0])))
	return('r')

def plot_processed_data(fileII,processingOptions,allFigs=None,melt_curve_plot_options=None):
	if allFigs == None:
		allFigs = initialize_all_Figs(processingOptions)
	# if melt_curve_plot_options == None:
	# 	melt_curve_plot_options = main_text_plot_options()
	tScale = processingOptions.timeLimits.timescale4plot
	tUnits = processingOptions.timeLimits.timeUnits

	processed_data = []
	Zenodo_folder = fileII[0].folder
	clear_folders_for_Zenodo(Zenodo_folder)
	for fileI in fileII:
		fname = '%s.json' % fileI.fnameProcessed
		processed_data.append(*load_processed_list(fileI.folder,[fname]))
		if processingOptions.PMT.seagul_options["Boolean"]:
		   copy_files_to_Zenodo_folders(fileI.folder,fname,destination=Zenodo_folder)
	for i, dd in enumerate(processed_data):
		dd.color2plot  = color_by_pressure(processingOptions,fileII[i].sample.pressure)

	DAC_name_dict = {
		'Vacuum-Be': 'vacuum',
		'Inconel6':'\\TwoLayerMishap',
		'Inconel2':'\\TheMistake',
		'RH1':'\\RhombTwo',
		'#2':'\\TheRhombus',
		'Inconel1':'\\QuickFIB',
		'Inconel3':'\\LilRhomby',
		'Inconel5':'\\TheBlowout',
		'Inconel3_50um':'\\MrStretchy',
		'200um-KBr':'\\KBrTwoHundred',
		'50um-KBr':'\\MrOrange',
		'#4_TheOval':'\\TheOval',
		'Z3':'\\Panama',
		}
				# 		['Vacuum','k',10],
				# ['Inconel1','blueviolet',20], # QuickFIB
				# ['200um-KBr',[0.2]*3,30],#200um-KBr 
				# ['RH1_Rhomb2','limegreen',40], #Rhomb2
				# 	# ['Inconel6','k'], # Two Layer Mishap
				# ['Inconel2','brown',50], # The Mistake
				# ['#2','b',35], # The Rhombus
				# ['Inconel3','darkmagenta',70], # LilRhomby
				# ['Inconel5','k',80], # The Blowout
				# 	['Inconel3_50um','yellow',90], # Mr. Stretchy
				# 	['50um-KBr','c',100],# Mr. Orange
	DAC_LaTex_dict = {
		'Vacuum':"In vacuum",
		'RH1_Rhomb2':1,# 		\def\RhombTwo{\#1}
		'#2':2,# \def\TheRhombus{\#2}
		'Inconel3':3,# \def\LilRhomby{\#3}
		'Inconel1':4,# \def\QuickFIB{\#4}
		'Inconel2':5,# \def\TheMistake{\#5}
		'Inconel5':6,# \def\TheBlowout{\#6}
		'200um-KBr':7,# \def\KBrTwoHundred{\#8}
		'Inconel3_50um':8,# \def\MrStretchy{\#7}
		'50um-KBr':9,# \def\MrOrange{\#9}
		'#4_TheOval':10,
		'Z3':11,
		}
	for k,v in DAC_LaTex_dict.items():
		if isinstance(v,int):
			ss =  '#%.0f' % v
		else:
			ss = v
		DAC_LaTex_dict[k] = ss
	# DAC_LaTex_dict = {
	# 	'Vacuum':'Vacuum',
	# 	'RH1_Rhomb2':'Rhomb 2',# 		\def\RhombTwo{\#1}
	# 	'#2':'The Rhombus',# \def\TheRhombus{\#2}
	# 	'Inconel3':'Lil Rhomby',# \def\LilRhomby{\#3}
	# 	'Inconel1':'Quick FIB',# \def\QuickFIB{\#4}
	# 	'Inconel2':'The Mistake',# \def\TheMistake{\#5}
	# 	'Inconel5':'The Blowout',# \def\TheBlowout{\#6}
	# 	'Inconel3_50um':'Mr. Stretchy',# \def\MrStretchy{\#7}
	# 	'200um-KBr':'200um-KBr',# \def\KBrTwoHundred{\#8}
	# 	'50um-KBr':'50um_KBr',# \def\MrOrange{\#9}
	# 	}

	def make_latex_table():
		def print_stats():
			aa = np.array(count['LR_TdT'])
			if aa.shape[0]>1:
				LL = [a for a in aa[:,0] if a != None]
				RR = [a for a in aa[:,2] if a != None]
				both = np.r_[LL,RR]
				if len(LL) == 0: # In case no melt plateaus on left side
					L = {"mean":'-',"std":'-'}
				else:
					L = {"mean":'%.0f' % np.mean(LL),"std":'%.0f' % np.std(LL)}
				if len(RR) == 0: # In case no melt plateaus on left side
					R = {"mean":'-',"std":'-'}
				else:
					R = {"mean":'%.0f' % np.mean(RR),"std":'%.0f' % np.std(RR)}
				print('\\hline')
				print(' '.join([
					'\\multicolumn{2}{c}{Mean and stdev $T_\plateau$:}',sep,
					' %.0f' % np.mean(both), sep,' %.0f' % np.std(both), sep,
					L["mean"], sep, L["std"], sep,
					R["mean"], sep, R["std"], sep,
					 blank,
					 end_line,
					 ]))
			print('\\hline')
			print('\\hline')
			return()

		def add_to_table():
			fileI = fileII[i_d]
			sam = fileI.sample
			lll = [DAC_name_dict[DAC] for DAC in DAC_name_dict.keys() if DAC in sam.DAC_name]
			if len(lll) > 1:
				# print('Multiple samples using same DAC found!')
				if "Inconel3" in sam.DAC_name:
					msg = 'Issue resolved'
					# print(msg)
				else:
					print('Sample list:', lll)
					raise Exception('Unresolved DAC name repeat')
			name = lll[-1]
			# if '50um-KBr' in dd.fnameProcessed:
			# 	print(dd.fnameProcessed)
			# 	print(dd.pressure)
			# 	pdb.set_trace()
			P_diamond = '%.1f' % dd.pressure 
			P_Fe = '%.1f' % dd.pressure 
			P_th = '%.1f' % dd.thermal_pressure_Tmelt
			fname = dd.fnameProcessed
			fname = fname.replace("_processed","")
			rr = ['\\tiny ',*['\\'+s if s in ['_','#'] else s for s in fname],' \\footnotesize']
			# rr = ['a'+b for b in fname]
			fname = ''.join(rr)

			TT_str = []
			TT = []
			melt_detection = []
			for side in ['Left','Right']:
				PMT = getattr(dd,side)
				melt = PMT.melt
				if hasattr(melt,'T') and melt.T != []:
					i2add = ['%.0f' % melt.T, sep, '%.0f' % melt.sigma_T, sep]
					TT.append(melt.T); TT.append(melt.sigma_T)
					melt_detection.append(True)
				else:
					i2add = [blank,sep, blank, sep]
					TT.append(None); TT.append(None)
					melt_detection.append(False)
				for item in i2add:
					TT_str.append(item)
			ss4header = [
				"\\footnotesize",
				"\\begin{tabular}{p{1cm} p{2.1cm} p{1.9cm} p{1cm}  p{0.9cm} p{0.9cm}p{0.9cm} p{0.9cm}  p{3.5cm}}",
				end_line,
				"\\hline",'\\hline',
				"&    &    &   &  Left   &    &  Right   &     &", end_line,
				'Sample', sep,
				'$P_\\Raman$(300 K)', sep,
				'$P_\\XRD$(300 K)', sep,
				'$P_\\thermal$', sep,
				'$T_\plateau$', sep,'$dT$', sep,
				'$T_\plateau$', sep,'$dT$', sep,
				'filename', end_line, 
				"&  (GPa)  & (GPa)  &  (GPa) &  (K)   &   (K) & (K)   & (K)    &   ",
				end_line,'\\hline', '\\hline'
				]

			ss2con = [
				name,sep,
				P_diamond,sep,
				P_Fe,sep,
				P_th,sep,
				*TT_str,
				fname, end_line
				]
			# Make repeats into blanks, except for case of sample repeat without pressure repeat
			ss2con_copy = copy.copy(ss2con)
			sample_repeat = False 
			pressure_repeat = False
			if i_d>0:
				for i_s, s in enumerate(ss2con):
					B1 = (s == ss2con_prev[i_s] and not(s in [sep,end_line]))
					if B1:
						# Set counters
						if i_s == 0:
							sample_repeat = True
						if i_s == 2:
							pressure_repeat = True
						if i_s != 0:
							ss2con_copy[i_s] = ditto
				if sample_repeat and pressure_repeat:
					ss2con_copy[0] = ditto
			count['total'] += np.sum(melt_detection)
			count['runs'] += 1
			count['lines'] += 1
			# B2 = (np.mod(count['lines'], n_lines_per_page) == 1)
			n_lines_Latex_caption = 7
			B2 = (np.mod(count['lines']+n_lines_Latex_caption, n_lines_per_page) == 1 or count["lines"]==1) 
			if sample_repeat:
				count['sample'] += 1
			else:
				count['sample'] = 1
			# print('COUNT', count)
			if sample_repeat and pressure_repeat:
				count['pressure']+= 1
			else:
				count['pressure'] = 1
				# Print statistics and reset
				if count['total']>1:
					try:
						print_stats()
					except:
						raise Exception(f"print_stats failed with {fname}")
					if not(B2):
						count['lines'] += 1
				count['LR_TdT'] = []
				# print('COUNT', count)
			count['LR_TdT'].append(TT)
			for dT in [TT[1],TT[3]]:
				if dT:
					count["dT_cumulative"].append(dT)
			count_str = '%% P:%.0f, sam:%.0f, runs:%.0f, total:%.0f' % (count['pressure'], count['sample'], count['runs'], count['total'])
			# OPTION TO FILTER OUT NO MELT DETECTION
			if not(any(melt_detection)):
				# return(ss2con_prev)
				print("WARNING: No melting detected for", fname)
			if B2:
				if count["lines"] != 1:
					print(ss_end_table)
					print(ss_begin_table)
				print(' '.join(ss4header))
			ss2con_copy.append(count_str)
			print(' '.join(ss2con_copy))
			return(ss2con)

		sep = ' & '
		blank = '-'
		ditto = '\"'
		end_line = '\\\\'
		ss_begin_table = "\\begin{table}[h]"
		ss_end_table = "\\end{tabular} \n \\end{table}  \n \\clearpage \\pagebreak "
		n_lines_per_page = 30
		count = {'total':0,'runs':0, 'lines':0, 'LR_TdT':[],"dT_cumulative":[]}
		# for file_set in all_files:

		for i_d,dd in enumerate(processed_data): 
			ss2con_prev = add_to_table()
		n_singles = count['runs']*2 - count['total']
		print('%% TOTALS: %.0f single detections, %.0f double detections' % (n_singles, count['runs']-n_singles))
		print_stats()
		print(ss_end_table)
		dT = count["dT_cumulative"]
		print('dT list with len = %.0f:' % len(dT))
		print('  median: %.0f K' % np.median(dT) )
		print('  mean: %.0f K' % np.mean(dT) )
		return()

	make_latex_table()

	corrected_V_Boolean = False
	
	if processingOptions.PMT.Vt_Boolean:
		gsFig2use = allFigs["PMT"]["PMT_Vt"]
		plt.figure(gsFig2use.figN)
		for dd in processed_data:
			epsilons = []
			for iSide, side in zip([0,1],['Left','Right']):
				PMT_V_standard = processingOptions.PMT.reference_Vbias_PMT_LeftRight[iSide]
				if PMT_V_standard:
					dlog10gain_over_deltaV = 1/140 #TheMistake/2022Oct20_GainScan_for_RSI.py
					# dlog10gain_over_deltaV = 1/120 #TheMistake/2022Oct20_GainScan_for_Melting.py
					dlog10gain_over_deltaV = 1/170 # TheBlowout/2023Jun3_175GPa_2us.py gain scan
					PMT_scale = 10**(dlog10gain_over_deltaV*(PMT_V_standard-dd.Vbias_PMT_LeftRight[iSide]))
				else:
					PMT_scale = 1
				if PMT_scale != 1:
					corrected_V_Boolean = True
				PMT = getattr(dd,side) 
				if not(hasattr(PMT,'T1color_f')) or PMT.T1color_f == []: # processed file has essentially no info for this side
					print('Skipping %s %s' % (dd.fnameProcessed, side))
					# if PMT.T1color_f == []: # processed file has essentially no info for this side
					for ii in iSide + np.r_[0,2,4,6]:
						 plt.gcf().sca(gsFig2use.axes[ii])
						 plt.plot([],[]) # to increment the color
				else:
					fff = PMT.OneTimeWindow
					plt.gcf().sca(gsFig2use.axes[iSide])
					#pdb.set_trace()
					tt1 = fff.timeRange4Fit
					time = np.array(PMT.time)
					if processingOptions.timeLimits.normalize_Boolean: 
						# pdb.set_trace()
						time = time / (dd.pulse_duration + 0.3e-6)*tScale
					ii_fit = np.where(np.logical_and(time>tt1[0], time < tt1[1]))[0]
					plt.plot(time*1e6,np.array(PMT.Vavg)*PMT_scale)
					plt.gcf().sca(gsFig2use.axes[2+iSide])
					yy  = np.array(PMT.V14f)*PMT_scale**(1/4)
					plt.plot(time*1e6,yy)
					plt.plot(time[ii_fit]*1e6,yy[ii_fit],'c')
					plt.gcf().sca(gsFig2use.axes[4+iSide])
					plt.plot(np.array(PMT.V14f)*PMT_scale**(1/4),np.array(PMT.dV14fdtf)*PMT_scale**(1/4))
					plt.gcf().sca(gsFig2use.axes[6+iSide])
					epsilons.append(fff.e)
					if processingOptions.PMT.wideband_Planck_Boolean:
						if hasattr(fff,'Vdense'):
							plt.plot(np.array(fff.wavelengths_4_Vdense)*1e9,np.array(fff.Vdense)*PMT_scale*1e3,'b')
							# print(fff.__dict__)
							plt.plot(np.array(fff.wavelengths)*1e9,np.array(fff.V_data)*PMT_scale*1e3,'o')
							plt.plot(np.array(fff.wavelengths)*1e9,np.array(fff.fit_V)*PMT_scale*1e3,'c.')
						else:
							print('WARNING: wideband_Planck_Boolean was likely False when creating this ..._processed.json')

			print('epsilons =', [round(ee,2) for ee in epsilons])#fff.__dict__.keys())
				# quit()
				#print(PMT.melt.__dict__)
				# print(PMT.__dict__.keys())
				#print(PMT.melt.__dict__.keys())

		# Add labels
		for iSide in [0,1]:
			tlim = processingOptions.timeLimits.t_limits4plot
			if not(tlim[0] == None or tlim[1] == None):
				for iii in [iSide,iSide+2]:
					gsFig2use.axes[iii].xlim(np.array(tlim)*1e6)
					gsFig2use.axes[iii].xlabel('Time ($\mu$s)')
			if corrected_V_Boolean:
				V_symbol = '$V^*$'
			else:
				V_symbol = 'V'
			plt.gcf().sca(gsFig2use.axes[iSide])
			plt.ylabel('%s$_\mathrm{avg}$ (V)' % V_symbol)
			plt.gcf().sca(gsFig2use.axes[2+iSide])
			plt.ylabel('-%s$^{1/4}$' % V_symbol)
			plt.gcf().sca(gsFig2use.axes[4+iSide])
			plt.xlabel('-%s$^{1/4}$' % V_symbol)
			plt.ylabel('d(-%s$^{1/4})$/dt' % V_symbol)
			plt.gcf().sca(gsFig2use.axes[6+iSide])
			plt.ylabel('%s (mV)' % V_symbol)
			plt.xlabel('Wavelength (nm)')            
			# plt.xlim(processingOptions.PMT.Tlimits)
			# plt.ylim(processingOptions.PMT.dTdt_limits)

	if processingOptions.PMT.OneColorPyrometry:
		gsFig2use = allFigs["PMT"]["OneColorPyrometry"]
		plt.figure(gsFig2use.figN)
		for dd in processed_data:
			for iSide, side in zip([0,1],['Left','Right']):
				PMT = getattr(dd,side) 
				if not(hasattr(PMT,'T1color_f')) or PMT.T1color_f == []: # processed file has essentially no info for this side
					for ii in iSide + np.r_[0,2]:
						 plt.gcf().sca(gsFig2use.axes[ii])
						 plt.plot([],[]) # to increment the color
				else:
					time = np.array(PMT.time)
					dTdt = np.array(PMT.dTdt_f)
					if processingOptions.timeLimits.normalize_Boolean: 
						time = time/ (dd.pulse_duration + 0.3e-6)*tScale
						dTdt *= (dd.pulse_duration + 0.3e-6)/tScale/PMT.OneTimeWindow.T
						tUnits = 'norm.'
					plt.gcf().sca(gsFig2use.axes[iSide])
					plt.plot(time/tScale,PMT.T1color_f)
					plt.gcf().sca(gsFig2use.axes[2+iSide])
					plt.plot(PMT.T1color_f,dTdt*tScale)

		# Add labels
		for iSide in [0,1]:
			plt.gcf().sca(gsFig2use.axes[iSide])
			plt.ylabel('Temperature (K)')
			plt.xlabel('Time (%s)' % tUnits)
			plt.ylim(processingOptions.PMT.Tlimits)
			tlim = processingOptions.timeLimits.t_limits4plot
			if not(tlim[0] == None or tlim[1] == None):
				plt.xlim(np.array(tlim)*1e6)
			plt.gcf().sca(gsFig2use.axes[2+iSide])
			plt.xlabel('Temperature (K)')
			if tUnits == 'norm.': uu = tUnits
			else: uu = 'K/%s' % tUnits
			plt.ylabel('dT/dt (%s)' % uu)
			plt.xlim(processingOptions.PMT.Tlimits)
			plt.ylim(processingOptions.PMT.dTdt_limits)

	if processingOptions.PMT.seagul_options["Boolean"]:
		if 1: # DIVIDE BY NAME
			# names = [
			# 	'Vacuum',
			# 	'RH1_Rhomb2',
			# 	'Inconel3', # LilRhomby
			# 	'Inconel5', # The Blowout
			# 		'Inconel1', # QuickFIB
			# 		'Inconel6', # Two Layer Mishap
			# 		'Inconel2', # The Mistake
			# 		'#2', # The Rhombus
			# 		'Inconel3_50um', # Mr. Stretchy
			# 		'200um-KBr',
			# 		'50um-KBr',
			# 	]
			ncz_list = [
				['Vacuum','k',10],
				['Inconel1','sienna',20], # QuickFIB
				['200um-KBr','b',30],#200um-KBr 
				['RH1_Rhomb2','limegreen',40], #Rhomb2
					# ['Inconel6','k'], # Two Layer Mishap
				['Inconel2','blueviolet',50], # The Mistake
				['#2',[0.2]*3,35], # The Rhombus
				['Inconel3','darkmagenta',70], # LilRhomby
				['Inconel5','k',80], # The Blowout
					['Inconel3_50um','yellow',90], # Mr. Stretchy
					['50um-KBr','c',100],# Mr. Orange
				]
			ncz_list = [
				['Vacuum','k',10],
				['Inconel1','blueviolet',20], # QuickFIB
				['200um-KBr',[0.2]*3,30],#200um-KBr 
				['RH1_Rhomb2','limegreen',40], #Rhomb2
					# ['Inconel6','k'], # Two Layer Mishap
				['Inconel2','brown',50], # The Mistake
				['#2','b',35], # The Rhombus
				['Inconel3','darkmagenta',70], # LilRhomby
				['Inconel5','k',80], # The Blowout
					['Inconel3_50um','yellow',90], # Mr. Stretchy
					['50um-KBr','c',100],# Mr. Orange
						["#4_TheOval",'r',110],#The Oval
						["Z3",'m',120],#Panama
				]
			if processingOptions.PMT.seagul_options["main_text_colors"]:
				ncz_list = [
					['Vacuum','k',10],
					['Inconel1','blueviolet',20], # QuickFIB
						# ['Inconel6','k'], # Two Layer Mishap
					['Inconel2','brown',50], # The Mistake
					['200um-KBr',[0.2]*3,30],#200um-KBr 
					['Inconel3','darkmagenta',70], # LilRhomby

					['#2','b',35], # The Rhombus
					['Inconel5','k',80], # The Blowout

					['RH1_Rhomb2','limegreen',40], #Rhomb2
						# ['Inconel3_50um','yellow',90], # Mr. Stretchy
						['50um-KBr','c',100],# Mr. Orange
							["#4_TheOval",'r',110],#The Oval
							["Z3",'m',120],#Panama
					]
			# names = [nc[0] for nc in name_color]
			all_names = [dd.fnameProcessed for dd in processed_data]
			names  = [ncz[0] for ncz in ncz_list if any([ncz[0] in n2 for n2 in all_names])]
			colors = [ncz[1] for ncz in ncz_list if any([ncz[0] in n2 for n2 in all_names])]
			zorder = [ncz[2] for ncz in ncz_list if any([ncz[0] in n2 for n2 in all_names])]

			if processingOptions.PMT.seagul_options["main_text_colors"]:
				# colors = color_maker.gist_rainbow(np.linspace(1,0, len(names)))
				colors = color_maker.hot(np.linspace(0, 0.7, len(names)))
				# colors = color_maker.summer(np.linspace(0, 1, len(names)))
				# colors = color_maker.jet(np.linspace(0, 1.0, len(names)))
				# colors = color_maker.turbo(np.linspace(0, 1.0, len(names)))
				#colors = color_maker.hsv(np.linspace(0.3, 1.0, len(names)))
			if 0: # avoid red
				colors = color_maker.turbo(np.linspace(0, 0.7, len(names)))
				colors = color_maker.nipy_spectral(np.linspace(0, 0.8, len(names)))
				# colors = color_maker.cool(np.linspace(0, 1.0, len(names)))
				# colors = ['k','g','orange','m','b','c','brown','yellow']*10
				# import matplotlib.colors as mcolors
				# colors = [key for key,val in mcolors.BASE_COLORS.items()][:-1]*10
				# colors = ['b', 'g', 'r', 'c', 'm', 'y', 'k', 'w'] # Default
				#colors = ['b', 'g', 'c', 'm', 'y', 'k']*10 # 
			if 0:
				colors = [[0.2]*3]*len(names)
				zorder = [0]*len(names)

			for i, dd in enumerate(processed_data):
				dd.color2plot = 'k'
				for i,n in enumerate(names):
					if n in dd.fnameProcessed:
						dd.color2plot = colors[i]
						dd.zorder = zorder[i]
						dd.DAC_label = DAC_LaTex_dict[n]
						# dd.DAC_label = n

		gsFig2use = allFigs["PMT"]["seagul"]
		fig1 = plt.figure(gsFig2use.figN)
		ax1 = gsFig2use.axes[0]
		# ax2 = fig1.add_axes([0.2, 0.7, 0.3, 0.2]) 
		ax2 = ax1.inset_axes([0, 1.05, 1.0, 0.3]) 
		cc = plt.rcParams['axes.prop_cycle'].by_key()['color']
		ii = 0
		all_eyes_on_Pm = True
		Pm_Tm_dPm_dTm = []
		# Recalculate sets using total pressure
		i_last_end = -1
		n_set = 0
		n_total_check = 0
		for i_dd, dd in enumerate(processed_data):
			p_tot = dd.pressure + dd.thermal_pressure_Tmelt
			for side in ["Left","Right"]:
				PMT = getattr(dd,side)
				if hasattr(PMT,'T1color_f') and len(PMT.T1color_f) and hasattr(PMT.melt,'timeRange4Fit'):
					n_set += 1 
					n_total_check += 1
			if i_dd < len(processed_data)-1:
				dd_next =  processed_data[i_dd+1]
				next_p_tot = dd_next.pressure + dd_next.thermal_pressure_Tmelt
				next_sam_name = dd_next.fnameProcessed
			else:
				next_p_tot = -1
				next_sam_name = '-1'
			if next_p_tot != p_tot:
				dd.end_set = True 
				dd.n_set = n_set
				n_set = 0
			else:
				dd.end_set = False
		print('n_total_check', n_total_check)

		for i_dd, dd in enumerate(processed_data):
			# if hasattr(dd,'seagul_options'):
			# 	pdb.set_trace()
			# 	seagul_options = dd.seagul_options
			# else:
			if 1:
				seagul_options = processingOptions.PMT.seagul_options
			for iSide, side in zip([0,1],['Left','Right']):
				PMT = getattr(dd,side) 
				if not(hasattr(PMT,'T1color_f')) or PMT.T1color_f == []:  # processed file has essentially no info for this side
					plt.plot([],[]) # to increment the color
				else:
					time = np.array(PMT.time)
					dTdt = np.array(PMT.dTdt_f)
					time_maxT = PMT.time[np.argmin(PMT.Vavg)]
					# time_maxT = dd.pulse_duration+seagul_options["t_beyond_pulse_duration"]
					direction = seagul_options["direction"] 
					if direction == "heat":
						B_save = True 
					else:
						B_save = False
					if direction == "xor":
						if PMT.melt.T == [] and PMT.freeze.T != []:
							direction  = "cool"
						else:
							direction  = "heat"
					if direction  == "heat":
						# ii_direction = np.where(dTdt>0)[0]
						ii_direction = np.where(time < time_maxT)[0]
						#Choose how close to pulse_duration to go: 
						ii_direction = np.r_[ii_direction[0]:ii_direction[-1]+1]
						transition = PMT.melt
					elif direction  == "cool":
						ii_direction = np.where(time > time_maxT)[0]
						#Choose how close to pulse_duration to go: 
						ii_direction = np.r_[ii_direction[0]-1:ii_direction[-1]]
						transition = PMT.freeze
					elif direction  == "both":
						transition = PMT.melt
						ii_direction = np.r_[0:len(time)]
					else:
						raise Exception("direction must be heat or cool")

					time = time[ii_direction]
					dTdt = dTdt[ii_direction]
					TT = np.array(PMT.T1color_f)[ii_direction]

					time = time/ (dd.pulse_duration + 0.3e-6)*tScale

					BB = hasattr(transition,'timeRange4Fit') and len(transition.timeRange4Fit)
					if BB:
						t_trans = transition.timeRange4Fit
						# if hasattr(PMT.freeze,'timeRange4Fit') and seagul_options["direction"] == "cool":
						# 	t_trans = PMT.freeze.timeRange4Fit
						# else:
						# 	t_trans = PMT.melt.timeRange4Fit 
						dTdt_trans = np.mean([PMT.dTdt_f[i] for i,t in enumerate(PMT.time) if (t>t_trans[0] and t<t_trans[1])])
						dTdt -= dTdt_trans
						# pdb.set_trace()
					else:
						if 0:
							print('WARNING: no dTdt_f found for %s %s' % (dd.fnameProcessed, side))
						# all_eyes_on_Pm = False
					# dTdt *= 10*(dd.pulse_duration + 0.3e-6)/tScale/PMT.OneTimeWindow.T
					# dTdt *= 10*(dd.pulse_duration + 0.3e-6)/1e-6/3000
					# dTdt *= 10*(dd.pulse_duration)/1e-6/2000
					dTdt *= 5000*(dd.pulse_duration)
					# dTdt *= 5e3*3e-6
					p_tot = dd.pressure+dd.thermal_pressure_Tmelt
					color = cc[ii]
					color = dd.color2plot
					if BB:
						ax1.plot(dTdt*tScale+p_tot, TT, color=color, zorder=dd.zorder, 
							alpha = processingOptions.PMT.seagul_options["alpha"])
						# if p_tot > 208:
						# 	print("WHY IS THIS REACHING 208 and my new code is reaching > 210 GPa??")
						# 	pdb.set_trace()
					if BB:
						# print(transition.T)
						if 0:
							ax2.plot(p_tot,transition.T,'.',
								color='r',
								# mfc=color,
								mfc = None,
								zorder=dd.zorder, 
								alpha =  processingOptions.PMT.seagul_options["alpha_points"])
						if BB and B_save:
							Pm_Tm_dPm_dTm.append([dd.pressure + dd.thermal_pressure_Tmelt,
								transition.T,
								5,
								transition.sigma_T])
						if dd.end_set:
							Tlim = seagul_options["T_limits"]
							if 0:
								y0 = 1.1*(Tlim[1]-Tlim[0]) + Tlim[0] 
								plt.text(p_tot,y0,
									'%.0f' % dd.n_set,
									fontsize = 11,
									rotation='vertical',
									horizontalalignment = 'center',
									color=color
									)
							else:
								y0 = 1#1.02*(Tlim[1]-Tlim[0]) + Tlim[0] 
								dy = 1#0.006*(Tlim[1]-Tlim[0])
								ax2.plot([p_tot]*2,[0,dd.n_set],'-',color=color,lw=2)
								# for i_dot in np.r_[0:dd.n_set]:
								# 	ax2.plot(p_tot,y0+i_dot*dy,
								# 		'.',ms = 0.8,
								# 		color=color,clip_on=False)
							handles, labels = plt.gca().get_legend_handles_labels()
							label = dd.DAC_label 
							if not(label in labels):
								ll, = plt.plot(-100,-100,'.',color=color,label = label,ms = 0)
			ii += 1
		if 1:
			plt.axes(ax1)
			legend = plt.legend( handlelength=0,
					fontsize = 9,
						facecolor=[0.9]*3, 
						framealpha=1,
						bbox_to_anchor = [1.05, 1.2],loc='upper left')
			legend.set_title('Sample')
			handles, labels = plt.gca().get_legend_handles_labels()
			for i_t, text in enumerate(legend.get_texts()):
				text.set_color(handles[i_t].get_color())
		ax2.set_ylabel("N")
		ax2.tick_params(labelbottom=False) 
		ax1.set_ylabel('Temperature (K)')
		# plt.ylim(processingOptions.PMT.Tlimits)
		if all_eyes_on_Pm:
			ax1.set_xlabel('Pressure (GPa), $dT/dt$ (scaled)')
		else:
			uu = 'norm'
			ax1.set_xlabel('dT/dt (%s)' % uu)
			for ax in [ax1,ax2]:
				ax.set_xlim(processingOptions.PMT.dTdt_limits)
		if "P_limits" in seagul_options:
			for ax in [ax1,ax2]:
				ax.set_xlim(seagul_options["P_limits"])
		if "T_limits" in seagul_options:
			ax1.set_ylim(seagul_options["T_limits"])

		print("Adding Geballe KCl, then KBr... (set extrapolated_P = True in Fe_melt_curve_main_text for full LaTex table)")
		add_Geballe_KCl(melt_curve_plot_options)
		add_Geballe_KBr(melt_curve_plot_options)

		if "add_Geballe_Simon" in seagul_options and seagul_options["add_Geballe_Simon"]:
			# B100 = "suppress Simon plot" in melt_curve_plot_options; print(B100); quit()
			add_Geballe_Simon(melt_curve_plot_options,draw_phase_boundaries = True)
			f_Simon = make_Geballe_Simon_function()
			double_check_working = False
			if double_check_working:
				print(Pm_Tm_dPm_dTm[-1][1], 'K measurement')
			add_plateau_T_correction(Pm_Tm_dPm_dTm)
			if double_check_working:
				print(Pm_Tm_dPm_dTm[-1][1], 'K corrected')
			Simon_misfit = []
			dT_list = []
			for PTdPdT in Pm_Tm_dPm_dTm:
				P,T,dP,dT = PTdPdT
				Simon_misfit.append(f_Simon(P)-T)
				dT_list.append(dT)
			print('Simon misfits:')
			print(' max(abs()): %.0f' % np.max(np.abs(Simon_misfit)))
			print(' rms: %.0f' % np.sqrt(np.mean(np.array(Simon_misfit)**2)))
			print(' median(abs()): %.0f' % np.median(np.abs(Simon_misfit)))

	if processingOptions.PMTvsE:
		for dd in processed_data:
			plt.figure(allFigs["PMTvsE"]["TR"].figN)
			ax0 = allFigs["PMTvsE"]["TR"].axes[0]
			plt.plot(dd.TvE["T4RT"],np.array(dd.TvE["R4RT"]),'-',color=dd.color2plot)
			plt.plot(300, dd.TvE["R_lowV"], '*',color = plt.gca().lines[-1].get_color())
			plt.ylabel('Resistance ($\Omega$)')
			plt.xlabel('Temperature (K)')
			if processingOptions.PMT.Tlimits != []:
				plt.xlim(processingOptions.PMT.Tlimits)
			if processingOptions.PMTvsE.Rlimits_vs_temperature != []:
				plt.ylim(processingOptions.PMTvsE.Rlimits_vs_temperature)

			plt.figure(allFigs["PMTvsE"]["Trho"].figN)
			ax0 = allFigs["PMTvsE"]["Trho"].axes[0]       
			plt.plot(dd.TvE["T4RT"],np.array(dd.TvE["rho4RT"])*1e8,'-',color=dd.color2plot)
			plt.plot(300, dd.TvE["rho_lowV"]*1e8, '*',color = plt.gca().lines[-1].get_color())
			plt.ylabel('Resistivity ($\mu\Omega$ cm)')
			plt.xlabel('Temperature (K)')
			if processingOptions.PMT.Tlimits != []:
				plt.xlim(processingOptions.PMT.Tlimits)
			rho_limits = processingOptions.PMTvsE.rho_limits_vs_temperature
			if rho_limits != []:
				plt.ylim(rho_limits)

			# OLD STUFF
			# r300K = r_300K_for_reduction(processingOptions.sample.pressure)
			# plt.figure(allFigs["PMTvsE"]["Trho_reduced"].figN)
			# ax0 = allFigs["PMTvsE"]["Trho"].axes[0]       
			# plt.plot(dd.TvE["T4RT"],np.array(dd.TvE["rho4RT"])/ r300K,'-',color=dd.color2plot)
			# plt.plot(300, dd.TvE["rho_lowV"]/ r300K, '*',color = plt.gca().lines[-1].get_color())
			# plt.ylabel('r by Gomi ')
			# plt.xlabel('Temperature (K)')
			# if processingOptions.PMT.Tlimits != []:
			# 	plt.xlim(processingOptions.PMT.Tlimits)
			# rho_limits = processingOptions.PMTvsE.rho_limits_vs_temperature
			# if rho_limits != []:
			# 	plt.ylim(rho_limits/(r_300K_for_reduction(pressure=70)*1e8))
			# xlim = plt.gca().get_xlim()
			# plt.plot(xlim,[1,1],'k--')
			# plt.xlim(xlim)

			# plt.figure(allFigs["PMTvsE"]["Tsigma"].figN)
			# ax0 = allFigs["PMTvsE"]["Tsigma"].axes[0]       
			# plt.plot(dd.TvE["T4RT"],1/np.array(dd.TvE["rho4RT"])*1e-6,'-',color=dd.color2plot)
			# plt.plot(300, 1/dd.TvE["rho_lowV"]*1e-6, '*',color = plt.gca().lines[-1].get_color())
			# plt.ylabel('Conductivity (MS/m)')
			# plt.xlabel('Temperature (K)')
			# if processingOptions.PMT.Tlimits != []:
			# 	plt.xlim(processingOptions.PMT.Tlimits)
			# # plt.ylim(0,ax0.get_ylim()[1])
			# # plt.ylim(0,)

			plt.figure(allFigs["PMTvsE"]["Tk"].figN)
			ax0 = allFigs["PMTvsE"]["Tk"].axes[0]
			plt.plot(dd.TvE["T4RT"],dd.TvE["k4kT"],'-',color=dd.color2plot)
			plt.plot(300, dd.TvE["k_lowV"], '*',color = plt.gca().lines[-1].get_color())
			plt.ylabel('k (W/m/K)')
			plt.xlabel('Temperature (K)')
			if processingOptions.PMT.Tlimits != []:
				plt.xlim(processingOptions.PMT.Tlimits)
			if processingOptions.PMTvsE.rho_limits_vs_temperature != []:
				plt.ylim(processingOptions.PMTvsE.k_limits_vs_temperature)

			plt.figure(allFigs["PMTvsE"]["Th"].figN)
			ax0 = allFigs["PMTvsE"]["Th"].axes[0]
			if "h4TE" in dd.TvE:
				plt.plot(dd.TvE["T4TE"],np.array(dd.TvE["h4TE"])*1e-3,'-',color=dd.color2plot)
			plt.ylabel('Enthalpy (kJ/mol)')
			plt.xlabel('Temperature (K)')
			if processingOptions.PMTvsE.h_limits != []:
				plt.ylim(processingOptions.PMTvsE.h_limits)

			plt.figure(allFigs["PMTvsE"]["CpT"].figN)
			ax0 = allFigs["PMTvsE"]["CpT"].axes[0]
			# pdb.set_trace()
			plt.plot(dd.TvE["T4TE"],dd.TvE["Cp"],'-',color=dd.color2plot)
			plt.ylabel('Cv (J/mol/K)')
			plt.xlabel('Temperature (K)')
			if processingOptions.PMTvsE.CmaxLimits != []:
				plt.ylim(processingOptions.PMTvsE.CmaxLimits)


	annotate_and_clean(processingOptions,allFigs)
			#dict_keys(['t4V', 'power', 't4T', 'T4T', 'T4RT', 'R4RT', 'T4TR', 'R4TR', 'R_lowV', 'rho4RT', 'rho_lowV', 'k4kT', 'k_lowV', 'T4TE', 'E4TE', 'Cp'])
	if processingOptions.PMT.plot_filename_text_Boolean:
		gsFig2use = allFigs["PMT"]["filenames"]
		plt.figure(gsFig2use.figN)
		cc = plt.rcParams['axes.prop_cycle'].by_key()['color']
		ii = 0
		for dd in processed_data:
			# print(dd.__dict__)
			# quit()
			try:
				ll, = plt.plot(0,0,color = cc[ii],label = dd.fnameProcessed)
			except:
				print('warning: cc[ii] probably does not exist')
				pdb.set_trace()
			# plt.text(0,ii,dd.fnameProcessed, color = cc[ii])
			ii += 1
		plt.legend(labelcolor='linecolor')
		handles, labels = plt.gca().get_legend_handles_labels()
		plt.gca().legend(handles[::-1], labels[::-1], loc='upper left',labelcolor='linecolor')

	# Add T2mark to final file -- PROBLEM because I switched from default = [], to default = ''.
	# allT2mark = []
	# for f in fileII:
	# 	pdb.set_trace()
	# 	allT2mark = np.r_[allT2mark,f.sample.T2mark]
	# fileII[-1].sample.T2mark = list(allT2mark)

	fileI.fnameSequence = 'Comparison_'
	savePMTfigs(processingOptions,fileII[0].folder,allFigs["PMT"],fileI)
	save_all_plots_as_one(fileII[0].folder)

	if processingOptions.PMTvsE:
		plt.figure(allFigs["PMTvsE"]["Trho"].figN)
		name2save = 'Comparison_PMTvsElectricalTrho.pdf' #% (datasets[-1].fileI.fnameSequence)
		# folder = datasets[-1].fileI.folder
		plt.savefig(fileII[0].folder+name2save,bbox_inches = "tight",transparent = False)
		print('Saved',name2save)

	return(allFigs)

def annotate_and_clean(processingOptions,allFigs):

	def try_to_close(figList,names2close):
		for name in names2close:
			if name in figList:
				figN = figList[name].figN
				if plt.fignum_exists(figN):
					plt.close(figN)
		return()

	if processingOptions.processE_Boolean:
		names2close = ["raw","IV","Rp","pE"]
		try_to_close(allFigs["E"],names2close)

	if processingOptions.PMTvsE:
		names2close = [
			"p_and_T","R_and_T",
			"dlogRdT","d2logRdT2",
			"TE",
			# "Th", "CpT"
			]

		try_to_close(allFigs["PMTvsE"],names2close)

		if 1: # Mark 3R
			plt.figure(allFigs["PMTvsE"]["Th"].figN)
			xlim = plt.gca().get_xlim()
			x2plot = np.array([300,xlim[1]])
			h2plot = 3*8.31*(x2plot-300)*1e-3
			plt.plot(x2plot,h2plot,'k--',linewidth = 1)
			plt.xlim(xlim)

			plt.figure(allFigs["PMTvsE"]["CpT"].figN)
			xlim = plt.gca().get_xlim()
			x2plot = np.array([0,xlim[1]])
			plt.plot(x2plot,[3*8.31]*2,'k--',linewidth = 1)
			# plt.plot(x2plot,[0]*2,'k-',linewidth = 1)
			plt.xlim(xlim)
			plt.ylim(0,)

	if processingOptions.color_scheme:
		fig, ax = plt.subplots(figsize=(6, 1), layout='constrained')
		cmap = getattr(cm,processingOptions.color_scheme['cm_key'])
		PP = processingOptions.color_scheme['pressure_range']
		norm = mpl_colors.Normalize(vmin=PP[0], vmax=PP[1])
		fig.colorbar(cm.ScalarMappable(norm=norm, cmap=cmap),
		             cax=ax, orientation='horizontal', label='Pressure (GPa) \n (isochoric extrapolation to 300 K)')
	return()