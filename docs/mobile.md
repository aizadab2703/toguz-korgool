# Android and iPhone versions

## Test today, no accounts

| Phone | How |
| --- | --- |
| Android | Download `toguz-korgool.apk` from the repository's **Releases → Android test build (latest)** (built by `.github/workflows/android.yml` on every push), open it on the phone and allow "install unknown apps". |
| iPhone or Android | Install **Expo Go** from the App Store / Google Play. On a computer: `cd app && npm install && npx expo start`, then scan the QR code (iPhone: with the Camera app). The phone and computer must be on the same Wi-Fi, or use `npx expo start --tunnel`. |
| Any browser | The web version (Vercel). On a phone, "Add to Home Screen" makes it look like an app. |

## Store versions (when ready to publish)

Both stores need a developer account in the team's name:

- **Google Play:** one-time $25, at play.google.com/console. Identity check can take a few days.
- **Apple App Store / TestFlight:** $99 per year, at developer.apple.com. Needed even to install on a real iPhone outside Expo Go.

Then, with a free Expo account (expo.dev):

```bash
cd app
npm install -g eas-cli
eas login
eas build --platform android --profile production   # .aab for Google Play
eas build --platform ios --profile production       # .ipa for App Store (asks for the Apple account)
eas submit --platform android
eas submit --platform ios
```

`eas build --profile preview` makes an installable test build (APK for Android, ad-hoc for registered iPhones).

Store listings need: app name and short description in Kyrgyz, Russian and English; screenshots (phone 6.7" and 5.5" for iOS); the icon (`app/assets/icon.png`, 1024 px); a privacy policy URL (the app collects no personal data); age rating (suitable for all ages, no ads, no in-app purchases).
