#!/bin/sh

APP_PATH=dist/Ryztart.app

iconutil -c icns Icon.iconset

source env/bin/activate
python setup.py py2app -p gitlab.v4,Crypto
deactivate

exit 0

remove_arch () {
    lipo -output build/lipo.tmp -remove "$1" "$2" && mv build/lipo.tmp "$2"
}
for i in ${APP_PATH}/Contents/Resources/lib/python3.7/lib-dynload/* ; do
    remove_arch ppc ${i}
    remove_arch i386 ${i}
done

# Import configuration related to code signing
source code-signing-config.sh

# Sign the app, frameworks, and all helper tools as required by the Mac App Store.
# (This example app has no helper tools.)
#
# NOTE: Inner frameworks and tools must be signed before the outer app package.
# NOTE: codesign with the -f option can incorrectly return exit status of 1
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements "$APP_PATH/Contents/Frameworks/Python.framework/Versions/3.7"
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Frameworks/*
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/WebKit/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/Crypto/Util/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/Crypto/Hash/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/Crypto/Cipher/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/Foundation/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/AppKit/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/CoreFoundation/*.so
codesign -s "$SIGNING_IDENTITY_APP" -f --entitlements app.entitlements $APP_PATH/Contents/Resources/lib/python3.7/lib-dynload/objc/*.so
codesign -s "$SIGNING_IDENTITY_APP" --options=runtime -f --entitlements app.entitlements "$APP_PATH/Contents/MacOS/python"
codesign -s "$SIGNING_IDENTITY_APP" --options=runtime -f --entitlements app.entitlements "$APP_PATH/Contents/MacOS/Ryztart"

rm Ryztart.app.zip
cd dist
rm Ryztart.app.zip
zip -yr Ryztart.app.zip Ryztart.app
mv Ryztart.app.zip ..
cd ..

productbuild --sign "Developer ID Installer: Vianney Lecroart" --identifier "com.winchgate.Ryztart" --version "0,1" --component "dist/Ryztart.app" /Applications Ryztart.pkg

#zraq-bkcg-mrjr-xqca
xcrun altool --notarize-app --file "Ryztart.pkg" --type osx --username "ulukyn@ryzom.com" --primary-bundle-id="com.winchgate.ryztart" -p zraq-bkcg-mrjr-xqca

exit 0
xcrun stapler staple "Ryztart.pkg"


