---
source_id: O05
language: en
commit: 14a371a8dbee7ea834152f8ac65e2d6d54a9c30a
raw_path: sources/official/VIC_5.1.0/docs/Documentation/Drivers/Image/Outputs.md
raw_sha256: 0230abd7b1eabcab6de4c7731237223aa308e97a5c32d749867c188ffec32872
status: reading_aid_review_scope_in_source_card
---

> Original wording retained. See the source card for conflicts, applicability and reviewed scope.

# VIC Model Outputs - Image Driver

## Model Results

The contents of the results files can be controlled by the user, by options/instructions in the global parameter file. If no output file instructions are given in the [global parameter file](../../index.md#o02), [VIC will create default output files with default variables.](../../index.md#o05)

[How to Control the Contents of VIC Output Files](../../index.md#o05)

[List of possible output variables](../../index.md#o05) (given in the file `vic_driver_shared_all.h`)

[Default Output Files](../../index.md#o05)

[How to Add New Output Variables (that aren't currently available)](../../index.md#o05)

## The VIC Runtime Logs

If the `LOG_DIR` variable is provided in the global parameter file, VIC will output its logging to a log file (file name is determined at runtime). The default logging location is `stderr`. The verbosity of these logs can be controlled by setting the `LOG_LVL` variable in the `Makefile`.

## State File (optional)

VIC can save the hydrologic state from any point in the simulation (usually the final state) to a file for the purpose of re-starting the simulation later (as an initial state file). This is useful for simulations that require lengthy spin-up periods or ensemble methods.

[State File Structure](../../index.md#o06)

The point at which the hydrologic state is saved, and the name/location of the state file, can be specified by the user in the [global parameter file](../../index.md#o02).
