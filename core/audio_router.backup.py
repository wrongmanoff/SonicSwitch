import subprocess
import uuid

class AudioRouter:
    "manageing audio thorugh pipewire's pulseaudio ionterface "
    def __init__(self):
        self.module_id = None
        self.combined_sink_name = None

    def _run(self, command):
        "executing pactl"

        return subprocess.run(
            ["pactl", *command],
            capture_output=True,
            text=True,
            check=True,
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
        #retrive all currently avaibale aduio output sink names and return them as a set
        result = self._run(["list", "short", "sinks"])

        return{
            line.split("\t")[1]
            for line in result.stdout.splitlines()
            if len(line.split("\t")) >= 2
        }

    
    def _move_existing_streams(self, sink_name):
        """Move active application streams to the selected output."""

        # Confirm that the destination sink exists.
        available_sinks = self.get_available_sinks()

        if sink_name not in available_sinks:
            raise RuntimeError(
                f"Destination sink '{sink_name}' was not created."
            )

        result = self._run(["list", "short", "sink-inputs"])

        stream_ids = []

        for line in result.stdout.splitlines():
            fields = line.split("\t")

            if fields:
                stream_ids.append(fields[0])

        for stream_id in stream_ids:
            try:
                self._run([
                    "move-sink-input",
                    stream_id,
                    sink_name
                ])

                print(f"Moved audio stream {stream_id}")

            except subprocess.CalledProcessError as error:
                # A stream may disappear while routing is in progress.
                print(
                    f"Skipped stream {stream_id}: "
                    f"{error.stderr.strip() or 'stream may have disappeared'}"
                )

    
    def _remove_previous_module(self):
        "removing the previouse combined sink"

        if self.module_id is not None : 
            self._run([
                "unload-module",
                str(self.module_id)
            ])

            self.module_id = None
            self.combined_sink_name = None

    def apply(self, selected_sinks):
        "applying hte audio config if one sink route direclty if mulitple sink create a combine sink"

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
        
        new_module_id = None
        

        try:
            if len(selected_sinks) == 1:
                target_sink = selected_sinks[0]

            else: 
                #generating unique sink
                unique_name = f"sonicswitch_{uuid.uuid4().hex[:8]}"

                result = self._run([
                    "load-module",
                    "module-combine-sink",
                    f"sink_name={unique_name}",
                    f"slaves={','.join(selected_sinks)}"
                ])

                new_module_id = int(result.stdout.strip())
                target_sink = unique_name

            #set teh new defalut output
            self._run([
                "set-default-sink",
                target_sink
            ])

            #move exisitesing audio streams.abs
            self._move_existing_streams(target_sink)

            if self.module_id is not None:
                self._remove_previous_module()

            self.module_id = new_module_id
            self.combined_sink_name = (
                target_sink if new_module_id is not None else None
            )

            print(f"Audio routing applied { target_sink}")
            return target_sink

        except Exception:
            if new_module_id is not None:
                try:
                    self._run([
                        "unload-module",
                        str(new_module_id)
                    ])
                except subprocess.SubprocessError:
                    pass
            
            raise
