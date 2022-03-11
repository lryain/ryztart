import platform
from io import BytesIO

import requests
import zipfile
from kyssModule import KyssModule


class RyzomContrib(KyssModule):

    def getUsedZones(self):
        return {"main": 100}

    def call_Install3DsMax(self):
        request, filename, zip = None

        if platform.system() == "Windows":
            url = 'http://dl.kaetemi.be/ryzom/bin/nel_plugins_3dsmax_2012_x86-0.10.0.7z'
            filename, _zip = self.get_zip_and_filename(url)
            _zip.extractall("C:\Program Files (x86)\Autodesk\/3ds Max (0.10.0)")
        else:
            print("You're on Linux or Macs, go fuck yourself.")


    def setup(self):
        self.log("Setup Contrib")

        values = {}
        html = self.getTemplateV2("main", values)
        self.setZone("main", html)

        KyssModule.setup(self)

    def get_zip_and_filename(self, u):
        req = requests.get(u)
        filename = u.split('/')[-1]
        _zip = zipfile.ZipFile(BytesIO(req.content))

        return filename, _zip
