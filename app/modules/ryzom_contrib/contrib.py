import getpass
import os.path
import platform
import urllib.request
from io import BytesIO

import requests
import zipfile
from kyssModule import KyssModule


class RyzomContrib(KyssModule):

    def getUsedZones(self):
        return {"main": 100}

    def setup(self):
        self.log("Setup Contrib")

        values = {}
        html = self.getTemplateV2("main", values)
        self.setZone("main", html)

        KyssModule.setup(self)

    def call_InstallBlender(self):
        url = None
        destination = None

        if platform.system() == "Windows":
            url = 'https://www.blender.org/download/release/Blender3.1/blender-3.1.0-windows-x64.zip'
            destination = os.path.join(os.path.join(os.environ['USERPROFILE']), 'Desktop')
        if platform.system() == "Linux":
            url = 'https://www.blender.org/download/release/Blender3.1/blender-3.1.0-linux-x64.tar.xz'
            destination = "/usr/local"

        self.unpack_and_install(url, destination)

    def unpack_and_install(self, url, destination):
        zip_path, _ = urllib.request.urlretrieve(url)

        with zipfile.ZipFile(zip_path, "r") as f:
            f.extractall(destination)

        #file_name = url.split('/')[-1]
        #request = requests.get(url)
        #print("Complete")

        #with zipfile.ZipFile(file_name, 'r') as zi:
        #    zi.printdir()
        #    zi.extractall(destination)
        #    print("Installed at : ", destination)


