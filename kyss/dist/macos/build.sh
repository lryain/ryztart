#!/bin/sh

source kyss/dev/unix/utils.sh

KYSS_DIST=../kyss/dist/macos
APP_NAME=Ryztart.app

if [ ! -d build ]
then
	mkdir build
fi

cd build

if [ ! -f ryztart_macos_app_base.zip ]
then
    c $Black$OnYellow "-= Downloading APP base =-"
    curl -k https://me.ryzom.com/ryztart_macos_app_base.zip -o ryztart_macos_app_base.zip
    unzip ryztart_macos_app_base.zip
fi

c $Cyan "-= Creating $APP_NAME =-"
rm -rf $APP_NAME 
mkdir $APP_NAME
mkdir $APP_NAME/Contents
mkdir $APP_NAME/Contents/MacOS
mkdir $APP_NAME/Contents/Resources

c $Cyan "-= Copying Macos Stuff in App =-"
cp $KYSS_DIST/Info.plist $APP_NAME/Contents
cp $KYSS_DIST/appIcon.icns $APP_NAME/Contents/Resources

c $Cyan "-= Copying Python, scripts and libs in APP =-"
cp $KYSS_DIST/Ryztart $APP_NAME/Contents/Macos
chmod a+x $APP_NAME/Contents/Macos/$PACKAGE_NAME
cp -r install/* $APP_NAME/Contents/Macos

c $Cyan "-= Copying Ryztart in App =-"
rm -rf ../app/__pycache__/
rm -rf ../app/modules/__pycache__/
rm -rf ../app/modules/*/__pycache__/
cp -r ../app $APP_NAME/Contents/Resources
cp -r ../ryztart.py $APP_NAME/Contents/Resources

c $Cyan "-= Installing required pip packages =-"
$APP_NAME/Contents/MacOS/python3 -m pip install -r $KYSS_DIST/../requirements.txt
$APP_NAME/Contents/MacOS/python3 -m pip install -r $KYSS_DIST/requirements.txt

c $Cyan "-= Cleaning MacOS folder =-"
rm -rf $APP_NAME/Contents/Macos/bin/

c $Cyan "-= Signing .so and executables =-"
source $KYSS_DIST/code-signing-config.sh
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements $KYSS_DIST/app.entitlements $APP_NAME/Contents/MacOS/lib/python3.9/site-packages/PIL/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements $KYSS_DIST/app.entitlements $APP_NAME/Contents/MacOS/lib/python3.9/site-packages/PIL/.dylibs/*.dylib
codesign -s "$SIGNING_IDENTITY_APP" --options=runtime --signature-size 9400 -f --entitlements $KYSS_DIST/app.entitlements $APP_NAME/Contents/MacOS/python3
codesign -s "$SIGNING_IDENTITY_APP" --options=runtime --signature-size 9400 -f --entitlements $KYSS_DIST/app.entitlements $APP_NAME/Contents/Resources/app/modules/ryzom_installer/RyzomClientPatcher

chmod a+x $APP_NAME/Contents/MacOS/python3 $APP_NAME/Contents/MacOS/Ryztart

c $Cyan "-= Creating and signing pkg =-"
productbuild --sign "Developer ID Installer: Goncalves Nuno" --identifier "com.winchgate.ryztart" --version "0.1" --component $APP_NAME /Applications Ryztart.pkg

notarizationRequestID=$(xcrun altool --notarize-app \
                                   --primary-bundle-id com.winchgate.ryztart \
                                   --username "ulukyn@gmail.com" \
                                   --password "fmrr-csgi-ewvw-cuzs" \
                                   --file Ryztart.pkg \
              | awk '/RequestUUID/ { print $$NF; }') ;\

while ! xcrun altool --notarization-info $notarizationRequestID \
                     --username "ulukyn@gmail.com" \
                     --password "fmrr-csgi-ewvw-cuzs" \
                     --output-format xml \
              | grep -q 'https://osxapps-ssl.itunes.apple.com/itunes-assets' ;\
    do sleep 5 ;\
    echo "." ;\
done ;\

xcrun stapler staple "Ryztart.pkg"
