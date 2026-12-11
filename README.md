# DSP Signal Lab

A Python desktop application for digital signal processing labs. Load discrete signals, visualize them in Tkinter, and compare computed results with the supplied lab files.

## Getting started

From the project directory, run the following command with Python 3.10 or newer, Tkinter, and a graphical desktop.

```sh
python main.py
```

On Windows, double-click [run.bat](run.bat) to open the unified app. On first use it creates a local virtual environment and installs the packages in [requirements.txt](requirements.txt).

## Tasks

| Task | Features | Windows launcher |
| --- | --- | --- |
| 1 · Signal operations | Add, subtract, scale, shift, and fold signals. | [Unified app](run.bat) |
| 2 · Signal generation | Generate sine and cosine waves, check sampling frequency, and compare two signals. | [run_task2.bat](run_task2.bat) |
| 3 · Quantization | Set levels or bits, inspect binary codes, and measure quantization error. | [run_task3.bat](run_task3.bat) |
| 5 · Time-domain processing | Compute moving averages, first and second derivatives, and linear convolution. | [run_task5.bat](run_task5.bat) |
| 6 · Fourier transform | Plot DFT magnitude and phase against frequency and reconstruct samples with IDFT. | [run_task6.bat](run_task6.bat) |
| 7 · Correlation | Compute normalized circular correlation, estimate delay, and classify recordings. | [run_task7.bat](run_task7.bat) |
| 8 · FIR filtering | Design low-pass, high-pass, band-pass, and band-stop filters and compare two filtering methods. | [run_task8.bat](run_task8.bat) |

### Task 1 · Arithmetic and time shifts

Open the first tab and load one or more text signals. The list shows the sample count and index range of each recording. Select a signal to scale, delay, advance, or fold it. Addition can combine several signals, and subtraction lets you choose the order of the two operands. Inspect the result as a stem plot, a line, or an index–value table, then save it as a text signal.

**Try it.** Load the two signals from [test_1](test_1/), add them, and compare the result with `add.txt`. Then delay the first signal by 3 samples. Its index range moves three places to the right while its sample values stay the same. [Operations](core/operations.py) · [Tests](test_task1.py)

### Task 2 · Wave generation and sampling

Choose a sine or cosine wave, set its amplitude, phase, signal frequency, and sampling frequency, and generate the samples in one of the two channels. The sampling indicator checks the Nyquist condition. Use the plot and table to compare channels, save a generated signal, or send it to Task 1.

**Try it.** Generate a 1 Hz cosine with amplitude 1, zero phase, and a sampling frequency of 4 Hz. The first four samples are approximately `[1, 0, -1, 0]`. Generate a sine with the same settings in the second channel and compare their starting values. [Wave generator](core/generation.py) · [Tests](test_task2.py)

### Task 3 · Quantization and binary encoding

Load an input signal or import one from Task 1 or 2. Choose the number of levels or bits. The uniform quantizer divides the amplitude range into intervals, represents each sample by its interval midpoint, and assigns a binary code. Inspect the sample table, interval codebook, and bitstream. The plot can overlay the original and quantized signals or show the error separately.

**Try it.** Quantize the same nonconstant signal with 2 bits and then 3 bits using the same range. The codebook grows from 4 to 8 levels and the step size halves. Compare the measured mean squared error and export the sample table to see which samples changed. [Quantizer](core/quantization.py) · [Tests](test_task3.py)

### Task 5 · Smoothing, derivatives, and convolution

Use a moving average to smooth a signal, first differences to measure changes between adjacent samples, and second differences to measure changes in slope. For linear convolution, load an input into each channel. Plot the output, compare it with an input, or check its indices and values against a reference file.

**Try it.** A three-sample moving average on `[1, 2, 3, 4]` produces `[2, 3]`. For convolution, load the lab's convolution preset, run the operation, and compare it with `Conv_output.txt`. [Lab cases](task5/testcases/) · [Operations](core/task5_operations.py) · [Tests](test_task5.py)

### Task 6 · Fourier analysis and reconstruction

Load time-domain samples and enter the sampling frequency in Hz. The DFT produces one complex coefficient per frequency bin. The two spectrum plots show its magnitude and phase, with adjacent bins separated by the sampling frequency divided by the sample count. Select a bin to edit its magnitude or phase, then apply IDFT to see the effect in the time domain. You can also load a saved spectrum and reconstruct directly.

**Try it.** Load the [eight-sample DFT input](Test%20Cases/DFT/input_Signal_DFT.txt) and enter 8 Hz. The bins are 1 Hz apart. The zero-frequency coefficient is 64, the sum of the input samples. Reconstruct the signal to recover the original sequence. Setting that coefficient to zero before reconstruction subtracts the mean of 8 from every sample. [Fourier operations](core/task6_operations.py) · [Tests](test_task6.py)

### Task 7 · Correlation

Run `python main_task7.py` or select **Task 7: Correlation** in the unified app. Load two equal-length signals to plot their correlation. Enter the sampling frequency to convert the peak lag to seconds. The lab example gives 5 samples at 100 Hz, or 0.05 seconds.

To classify a recording, select the test signal and both training folders. The application compares the mean peak correlation for each class. In the supplied recordings, class A represents down movement and class B represents up movement. [Correlation lab files](Correlation%20Task%20Files/)

**Try it.** Select the two files beginning with `TD_input` in `Point2 Time analysis` and compute the delay. Then select a recording from `point3 Files/Test Signals` and classify it. The result includes both class scores so you can see how closely they agree. [Correlation operations](core/task7_operations.py) · [Tests](test_task7.py)

### Task 8 · FIR filtering

Run `python main_task8.py` or select **Task 8: FIR filters**. Choose a filter type and enter the sampling frequency, cutoff or band edges, stopband attenuation, and transition width. You can also load a lab specification file.

Plot or export the symmetric coefficients, then load a signal to compare direct convolution with zero-padded DFT multiplication followed by IDFT. The eight lab cases cover coefficient design and filtered ECG outputs for all four filter types. [FIR test cases](FIR%20test%20cases/)

**Try it.** Load the specifications and ECG recording from [case 2](FIR%20test%20cases/Testcase%202/). The 8 kHz sampling frequency, 1.5 kHz cutoff, 500 Hz transition band, and 50 dB attenuation produce a 53-tap Hamming low-pass filter. Filtering the 400-sample ECG produces 452 samples. The two output curves should overlap. The panel reports their maximum absolute difference. [FIR operations](core/task8_operations.py) · [Tests](test_task8.py)

## Signal files

The course time-domain format starts with three header lines followed by one index and one sample value per row. For example, this signal contains three samples starting at index −1.

```text
0
0
3
-1 2
0 4
1 6
```

The time-domain reader also accepts a single sample-count header. Task 6 spectrum files store magnitude and phase pairs, with phase in radians. Task 7 also reads the single-column training recordings supplied with the correlation lab.

## Tests

Run the comprehensive suite from the project directory. GUI tests require a graphical session.

```sh
python comprehensive_test.py
```

To run the individual task suites and the display tests as well:

```sh
python -m unittest comprehensive_test test_task1 test_task2 test_task3 test_task5 test_task6 test_task7 test_task8 test_gui_display
```

On Windows, [run_tests.bat](run_tests.bat) runs the full command above. The display tests open the application at its default and minimum sizes, check access to the tabs and sidebar controls, and inspect the plotted data and axis labels. Tasks 1, 5, 6, 7, and 8 also offer verification from the GUI.

## Source layout

| Component | Task 6 · Fourier | Task 7 · Correlation | Task 8 · FIR |
| --- | --- | --- | --- |
| Algorithms | [core/task6_operations.py](core/task6_operations.py) | [core/task7_operations.py](core/task7_operations.py) | [core/task8_operations.py](core/task8_operations.py) |
| Public API | [dsp/task6.py](dsp/task6.py) | [dsp/task7.py](dsp/task7.py) | [dsp/task8.py](dsp/task8.py) |
| GUI panel | [gui/task6_panel.py](gui/task6_panel.py) | [gui/task7_panel.py](gui/task7_panel.py) | [gui/task8_panel.py](gui/task8_panel.py) |
| Standalone app | [main_task6.py](main_task6.py) | [main_task7.py](main_task7.py) | [main_task8.py](main_task8.py) |
| Tests | [test_task6.py](test_task6.py) | [test_task7.py](test_task7.py) | [test_task8.py](test_task8.py) |
