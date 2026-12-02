import pytest

from facefusion.execution import create_inference_providers, create_value_and_unit, detect_execution_devices, get_available_execution_providers, has_execution_provider


def test_has_execution_provider() -> None:
	assert has_execution_provider('cpu') is True
	assert has_execution_provider('openvino') is False


def test_get_available_execution_providers() -> None:
	assert 'cpu' in get_available_execution_providers()


def test_create_inference_providers() -> None:
	inference_providers =\
	[
		('CUDAExecutionProvider',
		{
			'device_id': 1,
			'cudnn_conv_algo_search': 'EXHAUSTIVE'
		}),
		'CPUExecutionProvider'
	]

	assert create_inference_providers(1, [ 'cpu', 'cuda' ]) == inference_providers


@pytest.mark.parametrize('text, expected', [
	('48 C', {'value': 48, 'unit': 'C'}),
	('48.37 C', {'value': 48, 'unit': 'C'}),
	('  6144\tMiB  ', {'value': 6144, 'unit': 'MiB'}),
	('12.5 %', {'value': 12, 'unit': '%'}),
	(None, None), ('', None), ('   ', None), ('N/A', None),
	('N/A C', None), ('[N/A]', None), ('invalid C', None),
	('48', None), ('48 C extra', None), ('nan C', None), ('inf C', None)
])
def test_create_value_and_unit(text, expected) -> None:
	assert create_value_and_unit(text) == expected


def test_detect_execution_devices_with_optional_decimal_metrics(monkeypatch) -> None:
	from facefusion import execution

	class NvidiaSmi:
		def communicate(self):
			return (b'''<nvidia_smi_log><driver_version>test</driver_version>
			<cuda_version>test</cuda_version><gpu><product_name>NVIDIA Test GPU</product_name>
			<fb_memory_usage><total>6144 MiB</total><free>5000.5 MiB</free></fb_memory_usage>
			<temperature><gpu_temp>48.37 C</gpu_temp><memory_temp>N/A</memory_temp></temperature>
			<utilization><gpu_util></gpu_util></utilization></gpu></nvidia_smi_log>''', None)

	monkeypatch.setattr(execution, 'run_nvidia_smi', lambda: NvidiaSmi())
	devices = detect_execution_devices()
	assert len(devices) == 1
	assert devices[0]['temperature'] == {'gpu': {'value': 48, 'unit': 'C'}, 'memory': None}
	assert devices[0]['utilization'] == {'gpu': None, 'memory': None}
	assert devices[0]['video_memory']['free'] == {'value': 5000, 'unit': 'MiB'}
