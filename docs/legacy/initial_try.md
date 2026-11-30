# Stage A: Initial Try & Environment Smoke Test - Findings & Conclusion

## 1. Overview
The objective of Stage A was to perform a smoke test of the ANSYS Mechanical APDL batch pipeline running from Fedora WSL against the Windows ANSYS 2022 R1 solver executable, verifying execution, licensing, and clean error logs before building model geometry.

## 2. Environment & Licensing Verification
- **WSL & Host OS**: Fedora Linux on WSL2 running on Windows 11/10.
- **Solver Binary**: `"C:\Program Files\ANSYS Inc\v221\ansys\bin\winx64\ANSYS221.exe"` (mapped to `/mnt/c/Program Files/ANSYS Inc/v221/ansys/bin/winx64/ANSYS221.exe` in WSL).
- **Working Directory**: `/mnt/c/ribtest` (`C:\ribtest` on Windows).
- **License Configuration**:
  - `ANSYSLMD_LICENSE_FILE`: `C:\Program Files\ANSYS Inc\Shared Files\licensing\license_files\ansyslmd.lic`
  - `ANSYS221_DIR`: `C:\Program Files\ANSYS Inc\v221\ANSYS`
  - `ANSYSLIC_DIR`: `C:\Program Files\ANSYS Inc\Shared Files\licensing`
  - The licensing client (`ansyscl.exe`) initialized, checked out the license, and checked it back in without license errors.

## 3. WSL-to-Windows Invocation Mechanics Discovered
During initial invocations, three key interop behaviors were diagnosed and resolved:
1. **Working Directory & UNC Paths**:
   - When executing Windows binaries from the default WSL home path (`/home/...`), Windows commands receive a UNC path (`\\wsl.localhost\...`), triggering console warnings or path resolution issues.
   - **Resolution**: Always change directory to `/mnt/c/ribtest` prior to invocation.
2. **Backslash Stripping in Command Arguments**:
   - In bash, unquoted or double-quoted Windows paths like `C:\ribtest\smoke.inp` have backslashes stripped (e.g. `\r` and `\s` become `r` and `s`), causing ANSYS to receive invalid file paths.
   - **Resolution**: Use single quotes or explicitly escaped backslashes (e.g., `'C:\ribtest\smoke.inp'`).
3. **Console Stdin / Pipe Blocking**:
   - Calling Windows executables directly from a WSL pseudo-terminal without redirecting standard input caused the process to wait on stdin handles.
   - **Resolution**: Redirect standard input (`< /dev/null`).

With these considerations applied, the batch invocation command executes reliably and fast:
```bash
"/mnt/c/Program Files/ANSYS Inc/v221/ansys/bin/winx64/ANSYS221.exe" \
  -b -i 'C:\ribtest\smoke.inp' \
  -o 'C:\ribtest\smoke.out' \
  -j smoke \
  -dir 'C:\ribtest' \
  -np 1 < /dev/null
```

## 4. Execution Output & Verification
- **Input File**: `smoke.inp` containing `/BATCH`, `/COM, Smoke test APDL run`, `FINISH`, `/EXIT,ALL`.
- **Exit Code**: `0`.
- **Elapsed Time**: 3.0 seconds (CP Time: 0.531 s).
- **Error Log (`smoke.err`)**:
  ```text
  /COM,ANSYS RELEASE 2022 R1           BUILD 22.1      UP20211129       20:31:09
  ```
  Zero errors, zero warnings.
- **Output Log (`smoke.out`) Tail**:
  ```text
  Total amount of I/O written to disk               :        0.0 GB
  Total amount of I/O read from disk                :        0.0 GB

  +------------------ E N D   A N S Y S   S T A T I S T I C S -------------------+


   *---------------------------------------------------------------------------*
   |                                                                           |
   |                       DISTRIBUTED ANSYS RUN COMPLETED                     |
   |                                                                           |
   |---------------------------------------------------------------------------|
   |                                                                           |
   | Ansys 2022 R1               Build 22.1         UP20211129     WINDOWS x64 |
   |                                                                           |
   |---------------------------------------------------------------------------|
   |                                                                           |
   | Database Requested(-db)  1024 MB    Scratch Memory Requested      1024 MB |
   | Maximum Database Used       1 MB    Maximum Scratch Memory Used      2 MB |
   |                                                                           |
   |---------------------------------------------------------------------------|
   |                                                                           |
   |        CP Time      (sec) =          0.531       Time  =  20:31:11        |
   |        Elapsed Time (sec) =          3.000       Date  =  11/18/2026      |
   |                                                                           |
   *---------------------------------------------------------------------------*
  ```

## 5. Conclusion
1. Direct batch execution of `ANSYS221.exe` from WSL is fully confirmed and reliable under the identified calling conventions.
2. The ANSYS licensing environment is healthy and operational.
3. Gate A criteria are completely satisfied. The environment is ready for Stage B (Baseline Solid Web model).
