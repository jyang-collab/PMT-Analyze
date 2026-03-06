"""
Created on Thu Sep  1 16:30:18 2022

@author: Zack Geballe

This code sends an email via the gmail account that Zack set up for . 

Please make your own gmail account, devoted to smtp, 
and create two step authentication with your cell phone, plus an App password, following: 
- Google's instructions, which you can find by searching your gmail help menu for "Sign in with App Passwords"
- If needed, the website: https://stackoverflow.com/questions/73026671/how-do-i-now-since-june-2022-send-an-email-via-gmail-using-a-python-script

"""


# smtp code from:
# https://stackabuse.com/how-to-send-emails-with-gmail-using-python/
# https://www.tutorialspoint.com/python/python_sending_email.htm
# https://www.geeksforgeeks.org/send-mail-gmail-account-using-python/


import smtplib

def gmail_alert(message= 'This is a test'):
   print('gmail alert stopped working')
   return()

   server_ssl = smtplib.SMTP_SSL('smtp.gmail.com', 465)

   smtp_gmail_account = "zack.smtp.for.python" 
   # Note password: automated experiments are 2cool4school !#
   destination_list = [
               #"zgeballe@carnegiescience.edu",
                    #   "jyang@carnegiescience.edu",
                     #  "fmiozzi@carnegiescience.edu",         
                       #"vdobrosavljevic@carnegiescience.edu",
                       ] # can list multiple

   ######### message to be sent
   email_text = """From: From Zack SMPT <%s>
   To: To Carnegie Zack <%s>
   Subject: SMTP Alert

   %s
   """ % (smtp_gmail_account,", ".join(destination_list),message)
   
   email_text = """From: Zack SMPT <%s>
   To: <%s>
   Subject:

   %s
   """ % (smtp_gmail_account,", ".join(destination_list),message)
   
   if False:
       print('Sending email alerts to these addresses: \n %s' % "\n ".join(destination_list))
    
        # Authentication
       server_ssl.login(smtp_gmail_account, "mkxugyixqyrowrnn")
    
        # sending the mail
       server_ssl.sendmail(smtp_gmail_account, destination_list, email_text)
    
        # terminating the session
       server_ssl.quit()
   else:
       print('_smpt4PMT.py not used')

if __name__ == "__main__":
   gmail_alert(message= 'test message')