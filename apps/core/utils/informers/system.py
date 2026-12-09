import datetime

import psutil

UNITS = ('kb', 'mb', 'gb', 'tb', 'pb', 'eb', 'zb', 'yb')


def human_size(value):
    if value is None:
        return '0'
    prefixes = {unit: 1 << (index + 1) * 10 for index, unit in enumerate(UNITS)}
    value = float(value)
    for unit in reversed(UNITS):
        if value >= prefixes[unit]:
            return '%.1f%s' % (value / prefixes[unit], unit)
    return '%d' % value


def human_percent(value):
    return f'{value:.1f}%'


class DiskInfoMaster:

    @staticmethod
    def _get_data(path):
        return psutil.disk_usage(path)

    @property
    def system_usage(self):
        usage = self._get_data('/')
        return {
            'total': human_size(usage.total),
            'percent': human_percent(usage.percent),
            'free': human_size(usage.free),
            'used': human_size(usage.used),
        }


class InfoMaster:

    @property
    def boot_time(self):
        return psutil.boot_time()

    @property
    def boot_time_str(self):
        return datetime.datetime.fromtimestamp(self.boot_time).strftime('%d.%m.%Y %H:%M:%S')


class CPUInfoMaster:

    @property
    def count(self):
        return psutil.cpu_count() or 0

    @property
    def count_real(self):
        return psutil.cpu_count(logical=False) or 0

    @property
    def percent(self):
        return psutil.cpu_percent(interval=0.5)

    @property
    def percent_str(self):
        return human_percent(self.percent)


class MemoryInfoMaster:

    @property
    def virtual(self):
        return psutil.virtual_memory()

    @property
    def total_str(self):
        return human_size(self.virtual.total)

    @property
    def available_str(self):
        return human_size(self.virtual.available)

    @property
    def free_str(self):
        return human_size(getattr(self.virtual, 'free', self.virtual.available))

    @property
    def used_str(self):
        return human_size(self.virtual.used)

    @property
    def percent_str(self):
        return human_percent(self.virtual.percent)


class SystemInfoMaster:

    def __init__(self):
        self.info = InfoMaster()
        self.cpu = CPUInfoMaster()
        self.memory = MemoryInfoMaster()
        self.disk = DiskInfoMaster()

    def as_dict(self):
        return {
            'boot_time': self.info.boot_time_str,
            'cpu_count': self.cpu.count,
            'cpu_count_real': self.cpu.count_real,
            'cpu_percent': self.cpu.percent_str,
            'memory_total': self.memory.total_str,
            'memory_available': self.memory.available_str,
            'memory_free': self.memory.free_str,
            'memory_used': self.memory.used_str,
            'memory_percent': self.memory.percent_str,
            'disk_data': self.disk.system_usage,
        }
