"""Opt-in messaging adapters for Telegram Bot API and WhatsApp Cloud API."""
import json
import os
import urllib.parse
import urllib.request

def _post(url,payload,headers=None,timeout=20):
    data=json.dumps(payload).encode("utf-8")
    req=urllib.request.Request(url,data=data,headers={"Content-Type":"application/json",**(headers or {})},method="POST")
    with urllib.request.urlopen(req,timeout=timeout) as response: return json.loads(response.read().decode("utf-8"))

class TelegramBot:
    def __init__(self,token):
        self.token=token.strip()
        if not self.token: raise ValueError("Telegram bot token is required.")
        self.base="https://api.telegram.org/bot"+self.token+"/"
    def send(self,chat_id,text):
        if len(text)>4000: text=text[:4000]
        return _post(self.base+"sendMessage",{"chat_id":str(chat_id),"text":str(text)})
    def updates(self,offset=None,timeout=10):
        query={"timeout":max(0,min(int(timeout),25))}
        if offset is not None: query["offset"]=int(offset)
        url=self.base+"getUpdates?"+urllib.parse.urlencode(query)
        with urllib.request.urlopen(url,timeout=35) as response: return json.loads(response.read().decode("utf-8"))

class WhatsAppCloud:
    def __init__(self,access_token,phone_number_id,api_version="v21.0"):
        self.token=access_token.strip(); self.phone_id=phone_number_id.strip()
        self.version=api_version
        if not self.token or not self.phone_id: raise ValueError("WhatsApp access token and phone number ID are required.")
    def send(self,to,text):
        payload={"messaging_product":"whatsapp","recipient_type":"individual","to":str(to),"type":"text","text":{"preview_url":False,"body":str(text)[:4000]}}
        return _post("https://graph.facebook.com/"+self.version+"/"+self.phone_id+"/messages",payload,{"Authorization":"Bearer "+self.token})
