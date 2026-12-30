
import subprocess
import uuid
import time


class AudioRouter:
    """Manage multiple audio outputs through PipeWire's PulseAudio interface."""

    MODULE_PREFIX = "sonicswitch_"

    def __init__(self):
        self.module_id = None
        self.combined_sink_name = None
        self.active_sink_name = None

    def _run(self, command):
        """Execute pactl and provide readable error messages."""
        result = subprocess.run(
            ["pactl", *command],
            capture_output=True,
            text=True,
            timeout=10
        )

        if result.returncode != 0:
            raise subprocess.CalledProcessError(
                result.returncode,
                ["pactl", *command],
                output=result.stdout,
                stderr=result.stderr
            )

        return result

    def get_available_sinks(self):
        """Return current sink names."""
        result = self._run(["list", "short", "sinks"])

        sinks = set()

        for line in result.stdout.splitlines():
            fields = line.split("\t")

            if len(fields) >= 2:
                sinks.add(fields[1])

        return sinks

    def get_default_sink(self):
        """Return the current default output sink."""
        result = self._run(["get-default-sink"])
        return result.stdout.strip()

    def _wait_for_sink(self, sink_name, timeout=5):
        """Wait until PipeWire exposes a newly created sink."""
        deadline = time.monotonic() + timeout

        while time.monotonic() < deadline:
            if sink_name in self.get_available_sinks():
                return True

            time.sleep(0.1)

        return False

    def _get_stream_snapshot(self):
        """Record the original destination of each existing stream."""
        sinks_result = self._run(["list", "short", "sinks"])
        inputs_result = self._run(["list", "short", "sink-inputs"])

        sink_ids = {}

        for line in sinks_result.stdout.splitlines():
            fields = line.split("\t")

            if len(fields) >= 2:
                sink_ids[fields[0]] = fields[1]

        snapshot = {}

        for line in inputs_result.stdout.splitlines():
            fields = line.split("\t")

            if len(fields) >= 2:
                stream_id = fields[0]
                sink_name = sink_ids.get(fields[1])

                if sink_name:
                    snapshot[stream_id] = sink_name

        return snapshot

    def _move_existing_streams(self, sink_name, snapshot):
        """Move streams; tolerate streams that disappear during routing."""
        if sink_name not in self.get_available_sinks():
            raise RuntimeError(
                f"Destination sink is unavailable: {sink_name}"
            )

        for stream_id in snapshot:
            try:
                self._run([
                    "move-sink-input",
                    stream_id,
                    sink_name
                ])

                print(f"Moved stream {stream_id}")

            except subprocess.CalledProcessError as error:
                print(
                    f"Skipped stream {stream_id}: "
                    f"{error.stderr.strip() or error.output.strip()}"
                )

    def _restore_streams(self, snapshot):
        """Best-effort restoration of streams to their original sinks."""
        available = self.get_available_sinks()

        for stream_id, original_sink in snapshot.items():
            if original_sink not in available:
                continue

            try:
                self._run([
                    "move-sink-input",
                    stream_id,
                    original_sink
                ])

            except subprocess.CalledProcessError:
                # The stream may have ended during rollback.
                pass

    def _unload_module(self, module_id):
        """Unload a tracked SonicSwitch module."""
        if module_id is None:
            return

        try:
            self._run(["unload-module", str(module_id)])
            print(f"Removed SonicSwitch module {module_id}")

        except subprocess.CalledProcessError as error:
            print(
                f"Could not unload module {module_id}: "
                f"{error.stderr.strip()}"
            )

    def apply(self, selected_sinks):
        """Apply one or multiple output devices."""

        selected_sinks = list(dict.fromkeys(selected_sinks))

        if not selected_sinks:
            raise ValueError("Select at least one audio device.")

        available = self.get_available_sinks()

        missing = [
            sink for sink in selected_sinks
            if sink not in available
        ]

        if missing:
            raise ValueError(
                f"Selected devices are unavailable: {missing}"
            )

        previous_default = self.get_default_sink()
        stream_snapshot = self._get_stream_snapshot()

        new_module_id = None
        target_sink = selected_sinks[0]

        try:
            if len(selected_sinks) > 1:
                unique_name = (
                    f"{self.MODULE_PREFIX}{uuid.uuid4().hex[:8]}"
                )

                result = self._run([
                    "load-module",
                    "module-combine-sink",
                    f"sink_name={unique_name}",
                    f"slaves={','.join(selected_sinks)}"
                ])

                new_module_id = int(result.stdout.strip())
                target_sink = unique_name

                if not self._wait_for_sink(target_sink):
                    raise RuntimeError(
                        "PipeWire did not register the combined sink "
                        "within the expected time."
                    )

            self._run(["set-default-sink", target_sink])

            self._move_existing_streams(
                target_sink,
                stream_snapshot
            )

        except Exception:
            print("Routing failed. Attempting rollback...")

            try:
                if previous_default in self.get_available_sinks():
                    self._run([
                        "set-default-sink",
                        previous_default
                    ])

                self._restore_streams(stream_snapshot)

            except Exception as rollback_error:
                print("Rollback warning:", rollback_error)

            if new_module_id is not None:
                self._unload_module(new_module_id)

            raise

        # New route is active. Now retire the previous combined sink.
        old_module_id = self.module_id

        self.module_id = new_module_id
        self.combined_sink_name = (
            target_sink if new_module_id is not None else None
        )
        self.active_sink_name = target_sink

        if old_module_id is not None and old_module_id != new_module_id:
            self._unload_module(old_module_id)

        print(f"Audio routing applied: {target_sink}")
        return target_sink
