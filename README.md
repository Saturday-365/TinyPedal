# TinyPedal 双语版 · Sectors Pro

[下载 Windows x64 双语版](https://github.com/Saturday-365/TinyPedal/releases) · [English quick start](#quick-start) · [原版项目](https://github.com/TinyPedal/TinyPedal) · [贡献者](./docs/contributors.md)

这是 [TinyPedal](https://github.com/TinyPedal/TinyPedal) 的社区分支。感谢原作者和所有贡献者。本分支增加了简体中文与英文桌面界面切换、中文右键菜单和独立的**分段计时 Pro** 组件。游戏内读数保留英文缩写。

This community fork adds a Simplified Chinese / English desktop interface, localized context menus and the optional **Sectors Pro** widget. In-game labels stay in English. Use the [fork releases](https://github.com/Saturday-365/TinyPedal/releases) for Windows builds or the `feature/i18n` branch for source.

## Windows 快速上手

1. 在 [Releases](https://github.com/Saturday-365/TinyPedal/releases) 的 **Assets** 下下载文件名以 `windows-x64.zip` 结尾的程序包。解压到独立的可写目录，运行 `TinyPedal\tinypedal.exe`。
2. 首次启动默认显示英文。打开 **Config → Application → Language (Restart Required)**，选择 **简体中文**，保存后完全退出并重新启动。切回英文时打开 **设置 → 应用程序 → 语言（重启后生效）**。
3. 游戏使用无边框或窗口模式。LMU 玩家请在游戏的 **Settings → Gameplay** 中开启 **Enable Plugins**。其他游戏见[接入说明](#supported-sims)。
4. 在 **模块** 中确认 **圈速差值** 已启用，再到 **组件** 勾选 **分段计时 Pro**。默认上赛道后显示浮窗。原有的 **分段计时** 可以继续单独使用。

**升级已有版本**　先从托盘退出 TinyPedal，备份原目录和 `%APPDATA%\TinyPedal`。将压缩包内 `TinyPedal` 文件夹中的全部程序文件和子目录合并覆盖到旧版 `tinypedal.exe` 所在目录。保留 `settings`、`deltabest`、`trackmap`、`checkpoints` 等个人数据目录。若修改过用户路径，请一并备份自定义目录。

## 分段计时 Pro · Sectors Pro

| 行驶中 · Live | 完圈后 · Last lap |
| --- | --- |
| ![行驶至 S2，白色指针标出当前进度](./docs/sectors-pro.png) | ![完圈后三个赛段的时间差与小段颜色](./docs/sectors-pro-last.png) |

上图为模拟遥测下的组件截图。每栏对应一个官方赛段，默认按距离等分为 **6 个小段**。色块按通过该小段的**用时**判定，只比较你自己的成绩。数字显示本赛段截至最近一个已完成小段，相对参考圈累计快慢了多少秒。图中 `S2 -0.150` 表示第二赛段目前快了 0.150 秒。

Each column shows one sector. The blocks compare your own elapsed time over each split. The signed gap compares the completed part of that sector with the selected reference lap. The screenshots use simulated telemetry.

| 默认颜色 | 判定规则 | Meaning |
| --- | --- | --- |
| 紫色 | 刷新个人历史小段最佳 | New personal best |
| 绿色 | 刷新本次会话小段最佳 | New session best |
| 红色 | 比个人历史小段最佳用时多 10% 或以上 | At least 10% slower than your best |
| 黄色 | 其他已完成且有参考纪录的小段 | Other completed split with a reference |
| 白色 | 当前小段进度 | Current progress |
| 浅灰 / 深灰 | 暂无参考纪录 / 尚未完成 | No reference / Pending |

判定按表中前四行的顺序进行。例如历史最佳为 5.000 秒，默认从 5.500 秒起显示红色。如果同时刷新本次会话最佳，则优先显示绿色。颜色、落后阈值、小段数量（1–24）和完圈停留时间（默认 5 秒）均可调整。也可以启用自定义检查点，按赛道的 `.tpcp` 文件划分小段。

**第一次上赛道时色条是灰色的？** 没有赛道地图时，先驶过 S1 和 S2 的计时线。已有个人最快圈数据可提供初始参考，否则请先完成一个有效圈。开启保存后，组件按赛道、车辆组别和小段划分分别记录成绩，默认保存在 `deltabest\*.microsectors.json`。只有经圈速差值模块确认的有效完整圈才会更新文件。

Purple takes priority over green, then red, then yellow. If there is no map or saved reference, complete a valid lap to learn the sector lines and establish a baseline. See [Sectors Pro settings](./docs/customization.md#sectors-pro) for split counts, checkpoints, colors and reference laps.

## About TinyPedal

TinyPedal is a Free and Open Source telemetry overlay application for racing simulation.

Focuses on minimalist design, light-weight and efficiency, extensive customization and data analysis. Features a large collection of highly configurable and performance-optimized overlay widgets, data calculation modules, advanced fuel calculator and editing tools.

Currently supports `Assetto Corsa Competizione`, `Le Mans Ultimate`, `rFactor 2`, and runs on `Windows` and `Linux`.

**TinyPedal is nonprofit project, developed and maintained by sim racing enthusiasts and volunteers.**\
See [docs\contributors.md](./docs/contributors.md) file for full list of developers and contributors.

[Upstream releases](https://github.com/TinyPedal/TinyPedal/releases) -
[Quick Start](#quick-start) -
[FAQ](https://github.com/TinyPedal/TinyPedal/wiki/Frequently-Asked-Questions) -
[User Guide](https://github.com/TinyPedal/TinyPedal/wiki/User-Guide) -
[Run on Linux](#running-on-linux) -
[License](#license)
---

![preview](https://user-images.githubusercontent.com/21177177/282278970-b806bf02-a83d-4baa-8b45-0ca10f28f775.png)

## Requirements

### Supported Sims
---

| API | Windows | Linux |
|:-:|:-:|:-:|
| [Assetto Corsa Competizione](#setup-for-assetto-corsa-competizione) | No plugin required | Requires third-party plugin |
| [Le Mans Ultimate](#setup-for-le-mans-ultimate) | No plugin required | Requires third-party plugin |
| [rFactor 2](#setup-for-rfactor-2) | rF2SharedMemoryMapPlugin | rF2SharedMemoryMapPlugin(Wine) |

### Display Mode
---

Game display mode must be set to `Borderless` or `Windowed` to show overlay. `Fullscreen` mode is not supported.

### Setup for Assetto Corsa Competizione
---

#### Windows

* There is no plugin required for accessing ACC's built-in `Sharedmemory API` on Windows.
* Require manual configuration to enable ACC's built-in `UDP API`, which provides additional data that is not available through `Sharedmemory API`. See below for details.

#### Linux

* ACC's built-in `Sharedmemory API` API can be selected on Linux, but may require third-party plugin to access, see [discussion #9](https://github.com/TinyPedal/TinyPedal/issues/9) for info.
* See below for enabling UDP API (same as Windows).

#### Enable UDP API

ACC's UDP API is required for accessing additional info, such as driver name, lap time, standings, etc. This API is disabled by default from game, which needs to be enabled manually.

1. Find `broadcasting.json` file in `Documents\Assetto Corsa Competizione\Config` folder.\
Note, if this file doesn't exist, launch game at least once, then it will be generated by game.
2. Open `broadcasting.json` with notepad.\
Note, make sure game is closed before editing.
3. Find a line that says `"updListenerPort"`, change its value (default `0`) to `9000`. Then save and close the file.
4. Restart game, done.

Additional notes:
* `"connectionPassword"` and `"commandPassword"` values in `broadcasting.json` file should be left blank.
* `"updListenerPort"` value in `broadcasting.json` file can be set to different number than `9000`, as long as it matches `URL Port` value from `API` config. Please refer to [Assetto Corsa Competizione API](https://github.com/TinyPedal/TinyPedal/wiki/User-Guide#assetto-corsa-competizione-api) section in User Guide for details.

### Setup for Le Mans Ultimate
---

#### Windows

* There is no plugin required for accessing LMU's built-in Sharedmemory API on Windows. However, make sure `Enable Plugins` option is turned `ON` from in game `Settings` -> `Gameplay` page.

#### Linux

* LMU's built-in API can be selected on Linux, but may require third-party plugin to access, see [discussion #9](https://github.com/TinyPedal/TinyPedal/issues/9) for info.

### Setup for rFactor 2
---

TheIronWolf's [rF2 Shared Memory Map Plugin](https://github.com/TheIronWolfModding/rF2SharedMemoryMapPlugin) is required for accessing `rFactor 2` API.

#### Windows

* Download the plugin from:\
https://github.com/TheIronWolfModding/rF2SharedMemoryMapPlugin#download

#### Linux

* Download the forked plugin for Wine from:\
https://github.com/schlegp/rF2SharedMemoryMapPlugin_Wine/blob/master/build

#### Install plugin

The plugin file is named `rFactor2SharedMemoryMapPlugin64.dll` and should be placed in `rFactor 2\Bin64\Plugins` folder.

Note, manually create this `Plugins` folder if it is missing.

#### Enable plugin in game

In game `Settings` -> `Gameplay` page, find `Plugins` section and toggle on `rFactor2SharedMemoryMapPlugin64.dll`.

After plugin enabled, must `restart game` to take effect.

Note, if game cannot generate `rFactor2SharedMemoryMapPlugin64.dll` entry in `CustomPluginVariables.JSON` file, make sure `VC12 (Visual C++ 2013) runtime` is installed, which can be found in game's `Support\Runtimes` folder.

## Quick Start

> [!IMPORTANT]
> Make sure required plugins for specific game are installed according to [Requirements](#requirements).
>
> DO NOT extract TinyPedal into `system` or `game` folder, such as `Program Files` or `rFactor 2` folder, otherwise it may fail to run.
>
> See [Frequently Asked Questions](https://github.com/TinyPedal/TinyPedal/wiki/Frequently-Asked-Questions) for common issues, and [User Guide](https://github.com/TinyPedal/TinyPedal/wiki/User-Guide) for usage info.
>
> For Linux user, please follow [Running on Linux](#running-on-linux) section for instruction.

1. Download the Windows x64 ZIP from [this fork's releases](https://github.com/Saturday-365/TinyPedal/releases), extract it into a clean folder and run `tinypedal.exe`. To change languages, open **Config → Application → Language (Restart Required)**, save and restart the app.

2. A tray icon will appear at system tray. If not shown, check hidden tray icon. `Right Click` on tray icon will bring up context menu.

3. Launch game, overlay will appear once vehicle is on track, and auto-hide otherwise. Auto-hide can be toggled On and Off by clicking `Auto Hide` from tray menu.

4. Overlay can be Locked or Unlocked by clicking `Lock Overlay` from tray menu. While Unlocked, click on overlay to drag around.

5. Enable **Sectors Pro** in the **Widget** panel and keep **Delta** enabled in **Module**. The original **Sectors** widget remains available independently. Right-click the tray icon and select **Config** to show the main window if hidden.

6. To quit APP, `Right Click` on tray icon and select `Quit`; or, click `Overlay` menu from main window and select `Quit`.

## Run from Source

### Dependencies:
* [Python](https://www.python.org/) 3.8, 3.9, or 3.10
* PySide2
* psutil
* [pyACCSharedMemory](https://github.com/TinyPedal/pyACCSharedMemory)
* [pyLMUSharedMemory](https://github.com/TinyPedal/pyLMUSharedMemory)
* [pyRfactor2SharedMemory](https://github.com/TinyPedal/pyRfactor2SharedMemory)

> [!IMPORTANT]
> Make sure to check Python version before installing additional dependencies.
>
> PySide2 may not be available for Python version higher than 3.10; or requires PySide6 instead for running with newer Python version. PySide6 is supported via command line argument, see [Command Line Arguments](https://github.com/TinyPedal/TinyPedal/wiki/User-Guide#command-line-arguments) in User Guide for details.

### Download source code

> [!NOTE]
> It is not recommended to download source code via `Code` button at the top of repository, as it doesn't contain required submodule files, and not convenient to update or sync source code.

Use [Git](https://git-scm.com/) tool and run following command to clone TinyPedal source code alongside required submodules:
```sh
git clone --recursive --branch feature/i18n https://github.com/Saturday-365/TinyPedal.git
cd TinyPedal
```

To update submodules, run command:
```sh
git submodule update --init
```

To use a specific bilingual release, check out its tag and update the submodules:
```sh
git checkout tags/v2.54.0-i18n.2
git submodule update --init --recursive
```

And to switch back to development branch, run:
```sh
git checkout feature/i18n
git submodule update --init --recursive
```

### Setup development environment

It is recommended to setup an isolated development environment for running and testing code, especially useful if multiple different versions of Python are installed.

To start, make sure required Python version was installed. Currently the primary supported Python version is `3.8`, which is used in this example.

First, we need to create a [Python virtual environment](https://docs.python.org/3/library/venv.html). Note, there are other ways or tools for managing virtual environment. This example utilizes Python's built-in module `venv`.

On windows, run following command in `Powershell` (replace the last part to your preferred path, either relative or absolute path):

```sh
py -3.8 -m venv '.virtualenvs\tinypedal_py38'
```

Then run following command to activate this virtual environment:

```sh
.virtualenvs\tinypedal_py38\Scripts\activate.ps1
```

Once activated, you can continue with [Install dependencies](#install-dependencies) section to install required package for this virtual environment, and running or building TinyPedal inside this virtual environment.

Finally, remember to activate this virtual environment (if haven't already) before installing packages or running the code.

### Install dependencies

Install additional dependencies by using command:
```sh
pip3 install PySide2 psutil
```

To start TinyPedal, type command from project root folder:
```sh
python run.py
```

## Build Executable for Windows

Executable file can be built with [py2exe](http://www.py2exe.org).

> [!NOTE]
> For building with `PySide2`, `py2exe` version `0.12.0.0` or higher is required (but no higher than `0.13.0.2`).\
> For building with `PySide6`, `py2exe` version `0.13.0.2` or higher is required.

To install `py2exe`, run command:
```sh
pip3 install py2exe
```

To install a specific `py2exe` version, such as `0.13.0.2`, run command:
```sh
pip3 install py2exe==0.13.0.2
```

To build executable file with `PySide2`, run command:
```sh
python build_win.py
```

Alternatively, to build with `PySide6` instead, run command:
```sh
python build_win.py --pyside 6
```

After building completed, executable file can be found in `dist\TinyPedal` folder.

The build script also supports command line arguments, type following command to check for available arguments:
```sh
python build_win.py --help
```

## Running on Linux

The procedure described in the [Run from Source](#run-from-source) section is mostly valid,
except some differences in the dependencies, and that no executable can be
built. The differences are explained here.

Configuration and data files will be stored in the defined user-specific
directories, default to:
```sh
$HOME/.config/TinyPedal/
$HOME/.local/share/TinyPedal/
```

The required Python packages are `PySide2`, `psutil` and `pyxdg`. Most distros
name the package with a prefix, like `python3-pyside2`, `python3-psutil` and
`python3-pyxdg`.

Some distros split `PySide2` in subpackages. If you don't find
`python3-pyside2` then you should install `python3-pyside2.qtgui`,
`python3-pyside2.qtwidgets` and `python3-pyside2.qtmultimedia`.

Alternatively, you can install them using `pip3` but this will bypass your
system package manager and it isn't the recommended option. The command to
install the dependencies with this method is:
```sh
pip3 install PySide2 psutil pyxdg
```

To start TinyPedal, type the following command:
```sh
./run.py
```

### Installation

Once you have a working instance of TinyPedal, created using the git command or
by unpacking the Linux release file, you can run the install script to install
or update TinyPedal on your system.

The install script will create a desktop launcher and will make `TinyPedal`
available as a command from the terminal.

The files will be installed at the `/usr/local/` prefix. You'll need
appropriate permissions to write there, for example, by using `sudo`.

You can run the script as (it doesn't support any arguments or options):
```sh
sudo ./install.sh
```

If you need persistent launch arguments (for example, to force `PySide6`), create
`~/.config/TinyPedal/launcher.conf` with:

```sh
TINYPEDAL_RUN_ARGS="--pyside 6"
```

The installed launcher and desktop entry will read this file automatically. This is mainly useful for ArchLinux where `PySide2` is deprecated.

### Known issues

- Some features may not be available or supported on Linux, such as `Global Hotkey`.
- Widgets don't appear over the game window in KDE. Workaround: enable `Bypass Window Manager` option in `Compatibility` dialog from `Config` menu in main window.
- Transparency of widgets doesn't work when desktop compositing is disabled. Workaround: enable `window manager compositing` in your Desktop Environment.

## Contributing

Please follow [Contributing Guidelines](CONTRIBUTING.md) for how to report issue, request feature, or contribute code.

## License

Copyright (C) 2022-2026 TinyPedal developers

TinyPedal is free software and licensed under the terms of the GNU General Public License as published by the Free Software Foundation, either version 3 of the License, or (at your option) any later version. TinyPedal is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY. See [LICENSE.txt](./LICENSE.txt) for more info.

TinyPedal icon, as well as image files located in `images` folder, are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).

Licenses and notices file for third-party software are located in `docs\licenses` folder, see [THIRDPARTYNOTICES.txt](./docs/licenses/THIRDPARTYNOTICES.txt) file for details.
