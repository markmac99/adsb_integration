# Copyright Mark McIntyre, 2026

# simple powershell script to collect the missing data file from my ASDB feeder
# load it into Textpad, and then push the updated version back

scp metsatpi:adsb/missingdata.csv c:\temp\updates.csv
Start-Process -FilePath 'textpad.exe' -ArgumentList c:\temp\updates.csv -Wait

$yn=read-host -prompt "Send Updates?"
if ($yn.tolower() -eq "y")
{
    scp c:\temp\updates.csv metsatpi:adsb/
}