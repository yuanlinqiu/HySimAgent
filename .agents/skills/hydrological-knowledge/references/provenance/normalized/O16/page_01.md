# VICGlobal: soil and vegetation parameters for the Variable Infiltration Capacity hydrological model | Zenodo

- Original: [page_01.html](../../index.md#o16)
- URL: https://zenodo.org/records/5038653
- SHA-256: `d845ed95a096aced12568b33cb569bf5c5404a7df3145b330fec78f3bf7af788`
- Status: normalized reading aid; complex table spans and mathematical notation require original-page checks.

<a id="block-0001"></a>
# VICGlobal: soil and vegetation parameters for the Variable Infiltration Capacity hydrological model

<a id="block-0002"></a>
### Authors/Creators

<a id="block-0003"></a>
- Jacob Schaperow1

<a id="block-0004"></a>
- Dongyue Li1

<a id="block-0005"></a>
- 1. UCLA

<a id="block-0006"></a>
## Description

<a id="block-0007"></a>
## VICGlobal: soil, vegetation, and elevation band input files for the VIC hydrological model

<a id="block-0008"></a>
Date updated: June 28, 2021

<a id="block-0009"></a>
Authors and affiliations: Jacob Schaperow (1), Dongyue Li (1,2) 1. Department of Civil and Environmental Engineering, UCLA 2. Department of Geography, UCLA Author contact info: [author contact omitted; see the official record]

<a id="block-0010"></a>
The current version, v1.6d improves upon v1.6c by splitting the image parameters by continent, reducing file sizes.

<a id="block-0011"></a>
v1.6c is the same as v1.6, except that the image mode parameters have been updated to reflect the changes made to the classic mode parameters (e.g. r0 and rmin are different, and albedo, fcanopy, and LAI are calculated based on snow-free values).

<a id="block-0012"></a>
## Overview

<a id="block-0013"></a>
VICGlobal is a dataset that can be used to run the Variable Infiltration Capacity (VIC) hydrological model over regional to continental scales. The dataset is at 1/16 degree resolution and has latitudinal coverage from -60 to 85 degrees. All files are referenced to the WGS84 ellipsoid and datum (EPSG code 4326).

<a id="block-0014"></a>
The vegetation parameter file uses the IGBP classification and use partial land use types. The vegetation parameter rooting depths and root fractions are based on the method of Zeng (2001). The vegetation library file is largely the same as that of Livneh et al. (2013; 2015); however, the monthly average LAI, canopy fraction, and albedo values for each land cover type are calculated based on MODIS observations from 2017, using the method of Bohn and Vivoni (2019).

<a id="block-0015"></a>
There are two vegetation libraries: one for the northern hemisphere, and one for the southern hemisphere, in order to account for the seasonality of LAI, canopy fraction, and albedo.

<a id="block-0016"></a>
WARNING: although it appears small in compressed form, the image driver parameter input file, VICGlobal_params.nc, is about 140 GB when unzipped. Users are encouraged to use the image mode parameters that are already split by continent. For example, the parameter file for Africa is about 19 GB.

<a id="block-0017"></a>
A data descriptor is in preparation for submission to Nature Scientific Data (https://www.nature.com/sdata/).

<a id="block-0018"></a>
Other VIC input datasets (coverage limited to North America): * Bohn and Vivoni MOD-LSP dataset: https://zenodo.org/record/2559631

<a id="block-0019"></a>
## List of contents

<a id="block-0020"></a>
Inputs for VIC-4 or the VIC-5 Classic Driver * Soil parameter file * Vegetation parameter file * Elevation band file * Vegetation library files (one each for the northern and southern hemispheres)

<a id="block-0021"></a>
Inputs for the VIC-5 Image Driver * Parameter file (global) * Domain file (global) * Parameter files for each continent * Africa * Australia * Eurasia (except Kamchatka) * Kamchatka * North America * Oceania (New Zealand and nearby islands) * South America * Domain files for each continent * GeoTiffs with continent masks

<a id="block-0022"></a>
Matlab codes for subsetting the VICGlobal parameters to a region of interest are also provided.

<a id="block-0023"></a>
## References

<a id="block-0024"></a>
* Bohn and Vivoni (2019). MOD-LSP, MODIS-based parameters for hydrologic modeling of North American land cover change. https://www.nature.com/articles/s41597-019-0150-2

<a id="block-0025"></a>
* Livneh et al. (2015). A spatially comprehensive, hydrometeorological data set for Mexico, the U.S., and Southern Canada 1950–2013. https://www.nature.com/articles/sdata201542

<a id="block-0026"></a>
* Livneh, B., Rosenberg, E. A., Lin, C., Nijssen, B., Mishra, V., Andreadis, K. M., Maurer, E. P. and Lettenmaier, D. P.: A long-term hydrologically based dataset of land surface fluxes and states for the conterminous United States: Update and extensions, J. Clim., 26(23), 9384–9392, doi:10.1175/JCLI-D-12-00508.1, 2013.

<a id="block-0027"></a>
* Zeng (2001). Global Vegetation Root Distribution for Land Modeling. Journal of Hydrometeorology. https://doi.org/10.1175/1525-7541(2001)002<0525:GVRDFL>2.0.CO;2

<a id="block-0028"></a>
## Files

<a id="block-0029"></a>
### continent_masks.zip

<a id="block-0030"></a>
### Files (1.5 GB)

<a id="block-0031"></a>
| Name | Size |  |
| --- | --- | --- |
| continent_masks.zip md5:f2a622809f8dcbd188d2ca26eb2eaa80 | 722.5 kB | Preview Download |
| domains.zip md5:3768b3e244ebd374c3b2747a8c6a07d3 | 1.7 MB | Preview Download |
| parameters_classic.zip md5:a2083995bc873ce08b2153740b4d1fc0 | 264.7 MB | Preview Download |
| parameters_continents.zip md5:5f209e951a697b9225e186af05242396 | 525.8 MB | Preview Download |
| parameters_global.zip md5:f9a9361b71ba8f9d7e6763e262788293 | 661.2 MB | Preview Download |
| readme.md md5:ea13e070cf36326280b98730803ac151 | 3.7 kB | Preview Download |
| subsetting.zip md5:6ae55cb9060fce267e38ff63d0b9ec54 | 13.1 kB | Preview Download |

<a id="block-0032"></a>
## Additional details

<a id="block-0033"></a>
### Related works

<a id="block-0034"></a>
- References

<a id="block-0035"></a>
- Dataset: https://zenodo.org/record/2559631 (URL)

<a id="block-0036"></a>
- Journal article: https://www.nature.com/articles/sdata201542 (URL)

<a id="block-0037"></a>
|  | All versions | This version |
| --- | --- | --- |
| Views Total views | 5,989 | 3,329 |
| Downloads Total downloads | 4,092 | 3,130 |
| Data volume Total data volume | 1.8 TB | 1.3 TB |

<a id="block-0038"></a>
More info on how stats are collected....

<a id="block-0039"></a>
## Versions

<a id="block-0040"></a>
## External resources

<a id="block-0041"></a>
- Indexed in

<a id="block-0042"></a>
- OpenAIRE

<a id="block-0043"></a>
## Communities

<a id="block-0044"></a>
## Keywords and subjects

<a id="block-0045"></a>
### Keywords

<a id="block-0046"></a>
- Variable Infiltration Capacity model

<a id="block-0047"></a>
- hydrology

<a id="block-0048"></a>
- VIC

<a id="block-0049"></a>
- land surface model

<a id="block-0050"></a>
## Details

<a id="block-0051"></a>
- DOI

<a id="block-0052"></a>
- DOI Badge DOI 10.5281/zenodo.5038653 Markdown [DOI](https://doi.org/10.5281/zenodo.5038653) reStructuredText .. image:: https://zenodo.org/badge/DOI/10.5281/zenodo.5038653.svg :target: https://doi.org/10.5281/zenodo.5038653 HTML <a href="https://doi.org/10.5281/zenodo.5038653">Image not bundled</a> Image URL https://zenodo.org/badge/DOI/10.5281/zenodo.5038653.svg Target URL https://doi.org/10.5281/zenodo.5038653

<a id="block-0053"></a>
- Resource type

<a id="block-0054"></a>
- Dataset

<a id="block-0055"></a>
- Publisher

<a id="block-0056"></a>
- Zenodo

<a id="block-0057"></a>
- Languages

<a id="block-0058"></a>
- English

<a id="block-0059"></a>
## Rights

<a id="block-0060"></a>
- License

<a id="block-0061"></a>
- Creative Commons Attribution 4.0 International The Creative Commons Attribution license allows re-distribution and re-use of a licensed work on the condition that the creator is appropriately credited. Read more

<a id="block-0062"></a>
## Citation

<a id="block-0063"></a>
## Export

<a id="block-0064"></a>
## Technical metadata

<a id="block-0065"></a>
- Created

<a id="block-0066"></a>
- June 28, 2021

<a id="block-0067"></a>
- Modified

<a id="block-0068"></a>
- June 29, 2021

