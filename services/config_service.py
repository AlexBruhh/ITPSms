
import configparser
import os

class ConfigService:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(ConfigService, cls).__new__(cls, *args, **kwargs)
            cls._instance.config = configparser.ConfigParser()
            
            # Determine the absolute path to the config file
            script_dir = os.path.dirname(os.path.abspath(__file__))
            project_root = os.path.dirname(script_dir)
            cls._instance.config_file = os.path.join(project_root, 'config', 'settings.ini')

            cls._instance.load_config()
        return cls._instance

    def load_config(self):
        if not os.path.exists(self.config_file):
            self._create_default_config()
        self.config.read(self.config_file, encoding='utf-8')

    def _create_default_config(self):
        config_dir = os.path.dirname(self.config_file)
        if not os.path.exists(config_dir):
            os.makedirs(config_dir)
        
        config = configparser.ConfigParser()
        config['DEFAULT'] = {'DB_PATH': os.path.join(os.path.dirname(config_dir), 'database', 'itp_reminder.db')}
        config['SCHEDULER'] = {'JOB_HOUR': '9', 'JOB_MINUTE': '0'}
        config['SMS'] = {
            'REMINDER_DAYS_BEFORE': '30,7,1',
            'SIMULATE_SMS': 'True',
            'COM_PORT': 'COM3',
            'BAUD_RATE': '9600'
        }
        config['COMPANY'] = {'NUME_FIRMA': 'My Company', 'LOCATIE': 'My Location'}
        config['MESSAGING'] = {
            'template': 'Buna ziua, {nume_client}. ITP-ul pentru masina cu numarul {nr_masina} expira in {zile_ramase} zile. Va asteptam la {nume_firma} {locatie}.'
        }
        config['GITHUB'] = {'TOKEN': ''}
        with open(self.config_file, 'w', encoding='utf-8') as f:
            config.write(f)
        self.config = config

    def get(self, section, option, fallback=None):
        return self.config.get(section, option, fallback=fallback)

    def getint(self, section, option, fallback=None):
        return self.config.getint(section, option, fallback=fallback)

    def getboolean(self, section, option, fallback=None):
        return self.config.getboolean(section, option, fallback=fallback)

    def set(self, section, option, value):
        if not self.config.has_section(section):
            self.config.add_section(section)
        self.config.set(section, option, value)

    def save(self):
        with open(self.config_file, 'w') as configfile:
            self.config.write(configfile)

# Singleton instance
config_service = ConfigService()
