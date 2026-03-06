'''
Created on Thurs, Dec 1, 2022

@author: Zack Geballe

Find and update "modified time" for all files created after a certain date, within a certain folder
'''

import os
import time
import datetime
import stat

#########################################################
############## Choose folder and cutoff date ##############

folder = "../outputs/Wlamp/2022Oct20-Nov23/"
#folder = "../outputs/Fe/Fe_Inconel3_LilRhomby_Oct2022/"
folder = "../outputs/AmbientP/May2022-Oct2022/"
#folder = "../outputs/AmbientP/Oct2022-Dec2022/"
#folder = '../outputs/Fe/Fe_Inconel2_Sep2022/'
#folder = '../outputs/Fe/Fe_Inconel6_TwoLayerMishap_Oct2022/'
#folder = '../outputs/Fe/Fe_Inconel1_Sep2022/'
#folder = '../outputs/Fe/Fe_#5_noFIB_SiO2_Oct2022/'
#folder = '../outputs/Fe/Fe_#2_Sep2022/'
folder = '../outputs/Fe/Fe_Rh1_Rhomb2_Nov2022/Heating/'
folder = '../outputs/Fe/Fe_Inconel3_LilRhomby_Feb2023/'
folder = '../outputs/Fe/Fe_#2_TheRhombus_Feb2023/'
folder = '../outputs/Fe/Fe_Inconel2_TheMistake_Jan2023/'

cutoff_date = datetime.date(2023,4,7)
cutoff_time = time.mktime(datetime.date.timetuple(cutoff_date))

print('##########')
print('Searching for metadata files accessed after ',cutoff_date)
fname_raw_to_load = []

#########################################################
############ Find accessed metadata files ################
for filename in os.listdir(folder):
	if 'metadata' in filename:
	    f = os.path.join(folder, filename)
	    access_date_time = time.ctime(os.stat(f)[stat.ST_ATIME])
	    access_time = time.mktime(time.localtime(os.stat(f)[stat.ST_ATIME]))
	    if access_time > cutoff_time:
	    	#print(filename)
	    	#print(year_float)
	    	fname_raw_to_load.append(filename[:-14])

print('##########')
print('Found the following:')
print(fname_raw_to_load)

#########################################################
################# Make endings ###############
endings2update = ['_Electrical.json','_metadata.json']
for side in ['Left','Right']:
	for ee2 in ['.jpg','.json']:
		endings2update.append('_%sPMT%s' %(side,ee2))
	for moment in ['heatPhoto','afh']:
		for view in ['Direct','Pinhole']:
			endings2update.append('_%s_%s_%s.jpg' %(moment,view,side))

print('##########')
print('Updating the modified date of the following endings:')
print(endings2update)

#########################################################
############## Update modified dates ############### 
print('##########')
print('Updating the following:')
### Update
modTime = time.mktime(time.localtime())
for f1 in fname_raw_to_load:
	for f2 in endings2update:
		ff = os.path.join(folder,f1+f2)
		if os.path.exists(ff):
			print(ff)
			os.utime(ff, (modTime, modTime)) # access time, modification time(ff)


