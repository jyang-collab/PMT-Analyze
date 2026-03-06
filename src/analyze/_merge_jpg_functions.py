"""
Created on Fri, Sep 30, 2022

@author: Zack Geballe

The functions here allow merging of jpgs to make a flip book.
""" 

from PIL import Image, ImageDraw, ImageFont, PSDraw, ImageOps
import glob
import numpy as np
import textwrap
import subprocess
import os.path
import pdb # For debugging

# from _load_PMT_calibration_functions import load_base_folder
# from _analyze_TR_functions import *

def cropJPG(input_path,cropDims):
    with Image.open(input_path) as im:

        # The crop method from the Image module takes four coordinates as input.
        # The right can also be represented as (left+width)
        # and lower can be represented as (upper+height).
        # (left, upper, right, lower) = (500, 350, 900, 750)

        # Here the image "im" is cropped and assigned to new variable im_crop
        im_crop = im.crop(cropDims)

    return(im_crop)

def wrapText(caption):
    wrapper = textwrap.TextWrapper(width=25) 
    word_list = wrapper.wrap(text=caption) 
    caption_new = ''
    for ii in word_list[:-1]:
        caption_new = caption_new + ii + '\n'
    caption_new += word_list[-1]
    return(caption_new)

def txtJPG(im,t2print,fontsize = 12):
    with im.convert("RGBA") as base:
    # with Image.open(input_path) as base:
        # make a blank image for the text, initialized to transparent text color
        txt = Image.new("RGBA", base.size, (255, 255, 255, 0))

        # get a font
        # fnt = ImageFont.truetype("/Library/Fonts/Microsoft/Arial.ttf", 40)
        fnt = ImageFont.truetype("/Library/Fonts/Microsoft/Arial.ttf", fontsize)
        # get a drawing context
        d = ImageDraw.Draw(txt)

        # draw text, half opacity grey
        d.text((10, 10), '%s' % (wrapText(t2print)), 
            font=fnt, 
            # fontsize = fontsize,
            align='center',
            # spacing = 50,
            #fill=(180, 180, 180, 128)
            )

        print(fontsize)
        # quit()
        out = Image.alpha_composite(base, txt).convert("RGB")

    return(out)

def add_margin(im, left_top  = [0,0]):
    #pdb.set_trace()
    lt = left_top
    width, height = im.size
    result = ImageOps.pad(im, (width+lt[0],height+lt[1]),centering=(1,1),color='white')
    #result = im
#    result = Image.new(pil_img.mode, (new_width, new_height))#, color)
#    result.paste(pil_img, (trbl[3], trbl[0]))
    return(result)


def appendImages(im_list,appendDirection = 'horizontal',nPixelsBuffer = 40):
    i = 0
    for im2add in im_list:
        im2add = np.asarray(im2add)
        if appendDirection != 'horizontal':
            if appendDirection == 'vertical':
                im2add = np.transpose(im2add,axes = (1,0,2))
            else:
                raise Exception('appendDirection must be horizontal or vertical')
        if len(np.shape(im2add)) > 2:
            if np.shape(im2add)[2] != 3:
                raise Exception('Not an RGB image!')
        else:
            print(im_list)
            raise Exception('Perhaps not an image?')
        if i > 0:
            #Add or subtract rows to make new image conform to N rows
            rowsNew = np.shape(im2add)[0]
            colsNew = np.shape(im2add)[1] 
            rows = np.shape(imArray)[0]

            if rowsNew > rows:
                im2add = im2add[:rows,:,:]
            if rowsNew < rows:
                fresh = np.ones((rows,colsNew,3))*255
                fresh = fresh.astype(dtype=np.uint8)
                fresh[:rowsNew,:,:] = im2add
                im2add = fresh
            buffer = np.ones((rows,nPixelsBuffer,3))*255
            buffer = buffer.astype(dtype=np.uint8)
            imArray = np.concatenate((imArray,buffer,im2add),axis =1)
        else:
            imArray = im2add
        i += 1

    if appendDirection == 'vertical':
        imArray = np.transpose(imArray,axes = (1,0,2))

    im = Image.fromarray(imArray)
    return(im)


def jpgs2OnePDF(listOfLists2append, fname2save, showFnameBoolean = True):
    '''From a bunch of jpgs...
    - crop
    - annotate
    - append_horizontally
    - convert to pdf
    - merge_pdfs
    '''
    def crop_etc(files,iPage):
        #im_list = []
        # for j in np.r_[0:len(files)]:
        im = cropJPG(files.paths[iPage], files.cropLeftUpperRightLower)
        if files.margin_left_top != [0,0]:
            im = add_margin(im,left_top = files.margin_left_top)
        if files.flip_Boolean:
            im = np.flipud(im)
        if files.resize_factor != 1:
            aa = files.cropLeftUpperRightLower
            width = aa[2]-aa[0]
            height = aa[3]-aa[1]
            rr = files.resize_factor
            newSize = (int(rr*width),int(rr*height))
            im = im.resize(newSize)
     #   annotation = '%s \n is here' % (all2append[j].fnames[i])
        if showFnameBoolean:
            annotation = '%s' % (files.fnames[iPage])
            im = txtJPG(im,annotation)
        if files.text2add != '':
            im = txtJPG(im,files.text2add,files.fontsize)
        return(im)


    nPages = 0
    for column in listOfLists2append:
        for files in column:
            if isinstance(files,list): #Caveat for columns within columns
                files = files[0]
            nPages = np.max((nPages,len(files.paths)))

    if nPages == 0:
        raise Exception('No pages. Quitting...')

    imList0 = []
    for iPage in np.r_[0:nPages]:
       # print('iPage',iPage)
        imList1 = []
        for jColumn in np.r_[0:len(listOfLists2append)]:
            print('Processing Page %i, Column %i' %(iPage,jColumn))
            imList2 = []
            for ff in listOfLists2append[jColumn]:
                # print(len(filesAndInfo.paths))
                # print(nPages)
                if not(isinstance(ff,list)):
                    ff = [ff]
                imList3 = []
                for filesAndInfo in ff:
                    if iPage < len(filesAndInfo.paths):
                        imList3.append(crop_etc(filesAndInfo,iPage))
               # pdb.set_trace()
                #print('imList3',imList3)
                image_out = appendImages(imList3,appendDirection='horizontal')
             #   print('hey')
             #   quit()
                imList2.append(image_out)
            if len(imList2)>0:
                image_out = appendImages(imList2, appendDirection='vertical')
                imList1.append(image_out)
            # image_out.show()
            # quit()
       # print('len1',len(imList1))
        image_out = appendImages(imList1,appendDirection='horizontal')
        # image_out.show()
        # quit()
        imList0.append(image_out)
    #print('len2',len(imList2))
    if len(imList0)>0:
        theRest = imList0[1:]
    else:
        theRest = []

    output_format ='pdf'
    fname2save+='.'+output_format
    try:
        output_path = listOfLists2append[0][0][0].folder
    except:
        try:
            output_path = listOfLists2append[0][0].folder
        except:
            output_path = listOfLists2append[0].folder 
    if imList0 == []:
        # pdb.set_trace()
        raise Exception('No pages created.')
    if not(os.path.exists(output_path)):
        raise Exception('path does not exist: \n %s' %output_path)
    ## To debug
   # pdb.set_trace()
   # plt.imshow(imList0[0])
   # plt.show()
    try:
        imList0[0].save(output_path+fname2save,
            output_format, 
            resolution=200.0, 
            save_all=True, 
            append_images=theRest)
        print('Saved', fname2save)
        print('open \"%s%s\"' % (output_path, fname2save))
    except:
        raise Exception('Saving failed! If using a PC, remember to close', fname2save, 'before running merger code.')
    return()

class jpgs2append:
    def __init__(self,
        folder,
        fileBase,
        fileEnd,
        ii = [1], 
        cropLeftUpperRightLower = (20, 20, 1000, 1000), 
        fontsize=40,
        resize_factor = 1,
        margin_left_top = [0,0],
        flip_Boolean = False,
        text2add = ''):
        self.folder = folder
        self.cropLeftUpperRightLower = cropLeftUpperRightLower
        self.fontsize = fontsize
        self.fnames = []
        self.flip_Boolean = flip_Boolean
        self.resize_factor = resize_factor
        self.margin_left_top = margin_left_top 
        self.text2add = text2add
        paths = []
        for i in ii:
            fileSearch = '%s*%.3i*%s' % (fileBase, int(i),fileEnd) 
            fileSearch = '%s_up-to-%.3i*%s' % (fileBase, int(i),fileEnd) 
            print('fileSearch',fileSearch)
            print('in', folder)
        #    quit()
            pathsFound = glob.glob(folder+fileSearch)
            if len(pathsFound) > 0:                                 
                paths.append(pathsFound[0]) #Just select the first find
            else:
                print('Warning: no file found.')
            #paths.sort()
        self.paths = paths
        for pp in self.paths:
            # folderSlash = '/'
            # if folderSlash in pp: #OLD CAVEAT
            #     i0 = pp.rfind(folderSlash)
            # else:
            if 1:
                i0 = 0 
            self.fnames.append(pp[i0:])
        print('Found %i files using searches like %s' %(len(self.fnames), fileSearch))
        