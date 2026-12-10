# Aftertone

Aftertone is a native macOS system-audio recorder for Apple Silicon. The first build qualifies the RiverFlow-to-macOS path with a local recorder and a native AppKit interface. It captures the stereo system mix as 32-bit float CAF at the tap’s sample rate and saves files in ~/Music/Aftertone.

## Run

Open Aftertone.app and choose **Start Recording**. Grant macOS system audio recording permission if prompted. Play audio, then choose **Stop and Save**. The first build uses native AppKit dialogs. It requires macOS 14.2 or later and was verified on macOS 26.5.1.

## Build from source

Use the Apple Silicon RiverFlow 0.36 development compiler and its matching native/compiler/compiler.rf2 source. Xcode command-line tools supply signing and packaging utilities.

    Scripts/build.sh /absolute/path/to/rf2c /absolute/path/to/native/compiler/compiler.rf2

The script checks the upstream source hash, applies the project-local compiler patch, tests the native ABI with a RiverFlow callback invoked by the system qsort, then signs build/Aftertone.app for local use. It refuses to overwrite an existing app.

All executable recorder code is in Flow/aftertone.flow. The compiler patch extends RiverFlow’s trusted native systems compiler with integer and pointer calls to system libraries and native-callable RiverFlow function addresses. AppKit, Objective-C, Core Audio, and AudioToolbox are macOS dependencies. Shell packaging and Python validation are development tools. The patch preserves RiverFlow’s upstream MIT notice.

The experimental ABI handles up to eight general-register arguments. Floating-point or aggregate arguments and variadic dispatch are still outside the implemented ABI. The recorder calls only the integer, pointer, and void signatures it needs. Its audio callback checks buffers and uses AudioToolbox’s pre-initialized asynchronous writer. The control thread stops and detaches the callback before reading its counters and finalizing the CAF.

## Verification

- The patched compiler reproduced its own unsigned image byte for byte.
- A normal macOS application launch displayed the AppKit recorder. Start and Stop exercised the .flow capture path.
- The live take contained 3,506,688 frames of 48 kHz stereo Float32 PCM. A known WAV fixture played through Finder Quick Look was independently identified in the CAF with 440 Hz on the left and 660 Hz on the right.
- Tests/verify-capture.py checks a saved 48 kHz CAF for that fixture. Device changes, protected streams, and sustained performance still need qualification.

## License

MIT. See [LICENSE](LICENSE).
