import os
import json
import requests
import zipfile
import subprocess
from tqdm import tqdm

URL = "https://ci.86box.net/job/86Box/lastSuccessfulBuild/api/json"
ROMS_URL = "https://github.com/86Box/roms.git"
ASSETS_URL = "https://github.com/86Box/assets.git"
BUILDTYPE = "Linux"
ARCH = "x64"
ASSETS_PATH = ""
INCLUDE_ASSETS = True
filename = "build.zip"


# region functions
def pullBuild():
    buildRequest = requests.get(URL)
    return buildRequest.json()


def determine_url(artifactJson):
    for artifacts in artifactJson['artifacts']:
        path = artifacts['relativePath']
        foundBuild = False

        if (BUILDTYPE in path) and (ARCH in path):
            finalPath = path
            foundBuild = True
            break

    if not(foundBuild):
        raise Exception(f"Unable to find correct build for {BUILDTYPE}_{ARCH}")
    else:
        return f'https://ci.86box.net/job/86Box/lastSuccessfulBuild/artifact/{finalPath}'


def download_file_with_pb(url, filename, download_message = 'Pulling latest build '):
    buildZip = requests.get(url, stream=True)
    blockTotal = int(buildZip.headers.get('content-length', 0)) # total file size in bytes

    # show progress bar with tqdm
    with tqdm(total=blockTotal, unit='B', unit_scale=True, desc=download_message) as pb:
        with open(filename, 'wb') as f:
            for data in buildZip.iter_content(1024): # 1024 is 1 kibybite
                f.write(data)
                pb.update(len(data))


def unzip(filename, pb_message = "Extracting build "):
    # unzip build
    if (BUILDTYPE == "Linux"):
        subprocess.run(['chmod', '+x', filename])

    elif (BUILDTYPE == "Windows"):
        with zipfile.ZipFile(filename, 'r') as buildZip:
            for member in tqdm(buildZip.infolist(), desc=pb_message):
                try:
                    buildZip.extract(member, '.')
                except zipfile.error as e:
                    pass
    else:
        # use native unzip command for mac build target
        subprocess.run(['unzip', '-oq', filename])

    # linux is an appimage so its quite stupid to delete it lmfao
    if (BUILDTYPE != "Linux"):
        os.remove(filename)


def clone():
    if (ASSETS_PATH != ""):
        os.chdir(os.path.expanduser(ASSETS_PATH))

    # github roms stuff
    if os.path.isdir('roms'):
        os.chdir('roms')
        subprocess.run(['git', 'pull'])
        os.chdir('..')
    else:
        subprocess.run(['git', 'clone', ROMS_URL])


    # download assets if requested
    if INCLUDE_ASSETS:
        if os.path.isdir('assets'):
            os.chdir('assets')
            subprocess.run(['git', 'pull'])
            os.chdir('..')
        else:
            subprocess.run(['git', 'clone', ASSETS_PATH])
        

# endregion

# region main stuff
if (__name__ == '__main__'):
    buildArtifact = pullBuild()
    url = determine_url(buildArtifact)

    # linux shit 
    if (BUILDTYPE == "Linux"):
        filename = "86Box.AppImage"

    # finally download
    download_file_with_pb(url, filename)
    unzip(filename)
    clone()


# endregion
