import unittest
from pathlib import Path
from app import VERSION

class InstallerTests(unittest.TestCase):
    def test_installer_sources_and_identity(self):
        base=Path(__file__).parent
        script=(base/'PDFJai.iss').read_text()
        self.assertIn(f'#define MyAppVersion "{VERSION}"',script)
        self.assertIn('PrivilegesRequired=lowest',script)
        self.assertIn('AppId=PDFJai.Desktop.Reader',script)
        self.assertIn('AppUserModelID: "PDFJai.Desktop.Reader"',script)
        self.assertIn('OutputBaseFilename=PDFJai-Setup',script)
        for name in ('PDFJai.ico','PDFJaiApp.ico','COPYRIGHT.txt','THIRD_PARTY_NOTICES.txt','README.md'):
            self.assertTrue((base/name).is_file())
            self.assertIn(name,script)
    def test_registration_and_clean_setup(self):
        script=Path(__file__).with_name('PDFJai.iss').read_text()
        self.assertNotIn('LicenseFile=',script)
        self.assertNotIn('InfoBeforeFile=',script)
        self.assertIn('ChangesAssociations=yes',script)
        self.assertIn('uninsdeletevalue',script)
        self.assertNotIn('Subkey: "Software\\Classes\\.pdf";',script)
        self.assertNotIn('Subkey: "Software\\RegisteredApplications"; ValueType: string; ValueName: "PDFJai"; ValueData: "Software\\PDFJai\\Capabilities"; Flags: uninsdeletekey',script)
