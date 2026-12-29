import tempfile
import unittest
from pathlib import Path
from scratch_server import bootstrap
from fastapi.testclient import TestClient


class IsolationTest(unittest.TestCase):
    def test_visual_states_never_queue_work_and_execution_is_blocked(self):
        with tempfile.TemporaryDirectory(prefix="openkerf-gauntlet-test-") as folder:
            kernel, server, marker = bootstrap(folder)
            try:
                client = TestClient(server.build_app())
                result = client.post('/api/gauntlet/state', json={'connection': 'disconnected', 'phase': 'paused'})
                self.assertEqual(result.status_code, 200)
                device = client.get('/api/status').json()['devices'][0]
                self.assertEqual(device['connection']['state'], 'disconnected')
                self.assertTrue(device['spooler']['jobs'][0]['paused'])
                self.assertEqual(len(kernel.device.spooler.queue), 0)
                self.assertEqual(client.post('/api/job/start').status_code, 409)
                self.assertEqual(client.post('/api/machine/jog', json={'dx_mm': 1}).status_code, 409)
                self.assertEqual(client.post('/api/gauntlet/state', json={'phase': 'typo'}).status_code, 422)
                self.assertEqual(client.post('/api/gauntlet/state', json={'connection': 'unknown', 'phase': 'idle'}).status_code, 200)
                self.assertEqual(client.get('/api/status').json()['devices'][0]['spooler']['jobs'], [])
                self.assertFalse(client.get('/api/design/capabilities').json()['z_step'])
                self.assertEqual(client.post('/api/gauntlet/state', json={'z_step': True}).status_code, 200)
                self.assertTrue(client.get('/api/design/capabilities').json()['z_step'])
                self.assertEqual(client.post('/api/gauntlet/state', json={'z_step': 'yes'}).status_code, 422)
                events = []
                async def capture(event):
                    events.append(event)
                server.bridge.broadcast = capture
                alarm = client.post('/api/gauntlet/alarm', json={'kind': 'usb_missing'})
                self.assertEqual(alarm.status_code, 200)
                self.assertEqual(events[0]['code'], 'pipe;usb_status')
                self.assertIn('USB connection did not exist', events[0]['args'][0])
                self.assertEqual(client.post('/api/gauntlet/alarm', json={'kind': 'usb_recovered'}).status_code, 200)
                self.assertEqual(client.post('/api/gauntlet/alarm', json={'kind': 'arbitrary signal'}).status_code, 422)
                self.assertEqual(len(kernel.device.spooler.queue), 0)
            finally:
                kernel()

    def test_all_storage_is_temporary_and_only_dummy_driver_is_loaded(self):
        with tempfile.TemporaryDirectory(prefix="openkerf-gauntlet-test-") as folder:
            root = Path(folder).resolve()
            kernel, server, marker = bootstrap(root)
            try:
                for path in marker["paths"].values():
                    self.assertTrue(Path(path).is_relative_to(root), path)
                self.assertTrue(Path(kernel._config_file).is_relative_to(root))
                self.assertTrue(Path(kernel.elements.op_data._config_file).is_relative_to(root))
                self.assertEqual(kernel.device.name, "Dummy Device")
                client = TestClient(server.build_app())
                machines = client.get('/api/machines').json()
                active = next(machine for machine in machines if machine['active'])
                self.assertTrue(active['configured'])
                profile = client.get('/api/library/active-machine')
                self.assertEqual(profile.status_code, 200)
                self.assertEqual(profile.json()['device_path'], active['path'])
                material = client.post('/api/library/materials', json={'name': 'Scratch plywood'})
                self.assertTrue(material.is_success, material.text)
                preset = client.post('/api/library/presets', json={
                    'material_id': material.json()['id'], 'machine_id': profile.json()['id'],
                    'operation': 'snijden', 'thickness_mm': 3, 'speed_mm_s': 20,
                    'power_percent': 40, 'source': 'handmatig',
                })
                self.assertTrue(preset.is_success, preset.text)
                self.assertEqual(len(client.get('/api/library/presets').json()), 1)
                self.assertIsNone(kernel.lookup("provider/device/ruida"))
                self.assertIsNotNone(kernel.lookup("render-op/make_raster"))
                self.assertFalse(marker["hardware"])
                self.assertTrue(any(getattr(route, "path", None) == "/api/gauntlet" for route in server.build_app().routes))
            finally:
                kernel()



class RuidaEmulatorTest(unittest.TestCase):
    def test_the_ruida_is_active_and_its_states_come_from_the_emulator(self):
        with tempfile.TemporaryDirectory(prefix="openkerf-gauntlet-test-") as folder:
            kernel, server, marker = bootstrap(folder, ruida_emulator=True)
            peer = server.gauntlet_peer
            try:
                self.assertEqual(kernel.device.path, "ruida")
                self.assertFalse(marker["hardware"])
                self.assertEqual(marker["emulator"]["ruida"], f"127.0.0.1:{peer.send_port}")
                client = TestClient(server.build_app())
                machines = client.get('/api/machines').json()
                self.assertEqual([m['path'] for m in machines if m['active']], ['ruida'])

                def post(**body):
                    answer = client.post('/api/gauntlet/state', json=body)
                    self.assertEqual(answer.status_code, 200, answer.text)
                    self.assertTrue(answer.json()['settled'], answer.text)
                    return answer.json()

                def device():
                    return next(d for d in client.get('/api/status').json()['devices'] if d['active'])

                post(connection='connected')
                self.assertEqual(device()['connection']['state'], 'connected')
                self.assertEqual(post(phase='paused')['machine_state'], 'paused')
                self.assertEqual(post(phase='running')['machine_state'], 'running')
                self.assertEqual(post(phase='moving')['machine_state'], 'moving')
                self.assertEqual(post(phase='idle')['machine_state'], 'idle')
                warned = post(second_client=True)['reading']
                self.assertEqual(warned['warning']['code'], 'ruida.secondClient')
                self.assertNotIn('warning', post(second_client=False)['reading'])
                self.assertEqual(post(connection='connecting')['reading']['state'], 'connecting')
                self.assertEqual(post(connection='disconnected')['reading']['state'], 'disconnected')
                self.assertEqual(post(connection='connected')['reading']['state'], 'connected')
                # Every datagram the line sent went to the emulator, on this computer.
                self.assertTrue(peer.received)
                self.assertEqual({r.source[0] for r in peer.received}, {"127.0.0.1"})
                self.assertEqual(client.post('/api/gauntlet/state', json={'phase': 'queued'}).status_code, 422)
                self.assertEqual(client.post('/api/job/start').status_code, 409)
                self.assertEqual(client.post('/api/machine/jog', json={'dx_mm': 1}).status_code, 409)
                self.assertEqual(client.post('/api/machine/connect').status_code, 409)
                scan = client.get('/api/machines/scan', params={'network': 'true', 'seconds': 0.5}).json()
                self.assertTrue(any('never probes the local network' in n for n in scan['notes']))
                self.assertEqual(len(kernel.device.spooler.queue), 0)
            finally:
                server.links.close()
                kernel()
                peer.close()

    def test_the_emulators_stored_files_stay_in_the_scratch_root(self):
        """An upload's `E8 02` + `E7 01 <name> 00` opens `<name>.rd` through the
        emulator's `get_safe_path`; here that lands under the scratch root, and the
        read-only controller routes list what is there."""
        import socket
        import time
        from openkerf_api.ruida import framing

        with tempfile.TemporaryDirectory(prefix="openkerf-gauntlet-test-") as folder:
            root = Path(folder).resolve()
            kernel, server, marker = bootstrap(root, ruida_emulator=True)
            peer = server.gauntlet_peer
            try:
                files = Path(marker["paths"]["ruida_files"])
                self.assertTrue(files.is_relative_to(root), files)
                self.assertEqual(files, peer.files.resolve())
                swizzler = framing.Swizzler()
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
                    sock.bind(("127.0.0.1", 0))
                    for payload in (b"\xe8\x02", b"\xe7\x01SCRATCH1\x00"):
                        sock.sendto(framing.frame(payload, swizzler),
                                    ("127.0.0.1", peer.send_port))
                    peer.wait_for(2)
                deadline = time.monotonic() + 2
                while not (files / "SCRATCH1.rd").exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                self.assertTrue((files / "SCRATCH1.rd").exists())
                client = TestClient(server.build_app())
                answer = client.post('/api/gauntlet/state', json={'connection': 'connected'})
                self.assertEqual(answer.status_code, 200, answer.text)
                self.assertTrue(client.get('/api/capabilities').json()['controller']['files'])
                listed = client.get('/api/controller/files')
                self.assertEqual(listed.status_code, 200, listed.text)
                self.assertEqual([f['name'] for f in listed.json()['files']['files']],
                                 ['SCRATCH1'])
            finally:
                server.links.close()
                kernel()
                peer.close()


if __name__ == "__main__":
    unittest.main()
