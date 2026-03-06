'''
Messing around with syncing
'''

import os
import time
import datetime
import stat


folder = "../outputs/Wlamp/2022Oct20-Nov23/"
cutoff_date = datetime.date(2022,11,30)
cutoff_time = time.mktime(datetime.date.timetuple(cutoff_date))

print('##########')
print('Searching for metadata files accessed after ',cutoff_date)
fname_raw_to_load = []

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

### Make endings ###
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

