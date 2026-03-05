import logging
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, Optional, Tuple


logger = logging.getLogger("infinity_arcade.main")


class GameLauncher:
    """Handles game process execution and lifecycle management."""

    def __init__(self) -> None:
        self.running_games: Dict[str, subprocess.Popen] = {}
        # Captured stderr from games that crashed after the initial 2-second
        # launch window.  Keyed by game_id.
        self.crash_logs: Dict[str, str] = {}
        # Background threads reading stderr from running processes.
        self._stderr_threads: Dict[str, threading.Thread] = {}

    # ------------------------------------------------------------------
    # Background stderr reader
    # ------------------------------------------------------------------

    def _stderr_reader(self, game_id: str, process: subprocess.Popen) -> None:
        """Read stderr from a running game process in a background thread.

        When the process terminates, any captured error output is stored in
        ``self.crash_logs[game_id]`` so the UI can surface it.
        """
        try:
            stderr_output = process.stderr.read() if process.stderr else ""
            process.wait()  # ensure process is fully done

            if process.returncode and process.returncode != 0:
                filtered = self._filter_stderr(stderr_output)
                if filtered:
                    self.crash_logs[game_id] = filtered
                    logger.warning(
                        f"Game {game_id} (PID {process.pid}) crashed after launch "
                        f"with return code {process.returncode}: {filtered[:300]}"
                    )
                else:
                    self.crash_logs[game_id] = (
                        f"Game exited with code {process.returncode} "
                        f"(no error details captured)"
                    )
            else:
                logger.debug(
                    f"Game {game_id} (PID {process.pid}) exited cleanly "
                    f"(return code {process.returncode})"
                )
        except Exception as exc:
            logger.debug(f"stderr reader for {game_id} stopped: {exc}")

    # ------------------------------------------------------------------
    # Stderr filtering (shared between launch and background reader)
    # ------------------------------------------------------------------

    @staticmethod
    def _filter_stderr(stderr: str) -> str:
        """Filter noisy warnings from stderr, returning only real errors."""
        if not stderr:
            return ""
        stderr_lines = stderr.strip().split("\n")
        actual_errors = []
        for line in stderr_lines:
            if any(
                skip in line
                for skip in [
                    "UserWarning",
                    "pkg_resources is deprecated",
                    "from pkg_resources import",
                    "pygame community",
                    "https://www.pygame.org",
                ]
            ):
                continue
            if line.strip() and any(
                indicator in line
                for indicator in [
                    "Error",
                    "Exception",
                    "Traceback",
                    'File "',
                    "line ",
                    "NameError",
                    "ImportError",
                    "SyntaxError",
                    "AttributeError",
                    "TypeError",
                    "ValueError",
                ]
            ):
                actual_errors.append(line)
        return "\n".join(actual_errors).strip()

    def launch_game_process(self, game_file: Path, game_id: str) -> Tuple[bool, str]:
        """Launch a game process and return (success, error_message).

        If the process exits within ~2 seconds we treat that as a failure for
        pygame-based games and capture stderr.  If it survives the window, a
        background thread continues to read stderr so that late crashes are
        still recorded in ``self.crash_logs``.
        """
        try:
            cmd = [sys.executable, str(game_file)]
            mode = "PyInstaller" if getattr(sys, "frozen", False) else "Development"
            logger.debug(f"{mode} mode - Launching: {' '.join(cmd)}")

            # pylint: disable=consider-using-with
            process = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
            )

            start_time = time.time()
            logger.debug(f"Game {game_id} subprocess started with PID {process.pid}")

            try:
                stdout, stderr = process.communicate(timeout=2)
                duration = time.time() - start_time
                logger.debug(
                    f"Game {game_id} subprocess (PID {process.pid}) EXITED after "
                    f"{duration:.3f}s with return code {process.returncode}"
                )

                filtered_stderr = self._filter_stderr(stderr)

                if process.returncode != 0:
                    error_msg = (
                        filtered_stderr
                        if filtered_stderr
                        else f"Game exited with code {process.returncode} but no error message was captured"
                    )
                    logger.error(
                        f"Game {game_id} failed with return code {process.returncode}: {error_msg}"
                    )
                    self._dump_output(stdout, stderr)
                    return False, error_msg

                logger.debug(
                    f"Game {game_id} exited quickly with return code 0; treating as successful"
                )
                self._dump_output(stdout, stderr)
                return True, "Game exited successfully"

            except subprocess.TimeoutExpired:
                # Timeout is good — means the game is still running.
                duration = time.time() - start_time
                self.running_games[game_id] = process
                logger.debug(
                    f"Game {game_id} subprocess (PID {process.pid}) STILL RUNNING "
                    f"after {duration:.3f}s timeout"
                )

                # Start a background thread to capture stderr in case the
                # game crashes later (after the 2-second window).
                t = threading.Thread(
                    target=self._stderr_reader,
                    args=(game_id, process),
                    daemon=True,
                    name=f"stderr-{game_id}",
                )
                t.start()
                self._stderr_threads[game_id] = t

                return True, "Game launched successfully"
        except Exception as e:
            logger.error(f"Error launching game {game_id}: {e}")
            return False, str(e)

    def get_crash_log(self, game_id: str) -> Optional[str]:
        """Return and clear any crash log captured for a game."""
        return self.crash_logs.pop(game_id, None)

    @staticmethod
    def _dump_output(stdout: str, stderr: str) -> None:
        if stdout:
            print("STDOUT:")
            print(stdout)
        if stderr:
            print("STDERR:")
            print(stderr)
        if not stdout and not stderr:
            print("No output captured")
        print("=" * 60)

    def stop_game(self, game_id: str) -> None:
        if game_id in self.running_games:
            try:
                process = self.running_games[game_id]
                logger.debug(
                    f"MANUALLY STOPPING game {game_id} subprocess (PID {process.pid})"
                )
                process.terminate()
                try:
                    process.wait(timeout=5)
                    logger.debug(
                        f"Game {game_id} subprocess (PID {process.pid}) terminated gracefully"
                    )
                except subprocess.TimeoutExpired:
                    logger.debug(
                        f"Game {game_id} subprocess (PID {process.pid}) did not terminate gracefully, killing..."
                    )
                    process.kill()
                    logger.debug(
                        f"Game {game_id} subprocess (PID {process.pid}) killed"
                    )
            except Exception as e:
                print(f"Error stopping game {game_id}: {e}")
            finally:
                del self.running_games[game_id]
                self._stderr_threads.pop(game_id, None)

    def cleanup_finished_games(self) -> None:
        finished: list[str] = []
        for game_id, process in self.running_games.items():
            if process.poll() is not None:
                return_code = process.returncode
                logger.debug(
                    f"Game {game_id} subprocess (PID {process.pid}) FINISHED with return code {return_code} - cleaning up"
                )
                finished.append(game_id)
        for game_id in finished:
            del self.running_games[game_id]
            self._stderr_threads.pop(game_id, None)
