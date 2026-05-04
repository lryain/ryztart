import os
import io
import sys
import gzip
import shutil
import tarfile
import datetime
import platform

from os import path as p

from kyss.module import KyssModule

class RyzomMods(KyssModule):

	def getUsedZones(self):
		return {"main": 100}

	# ------------------------------------------------------------------
	# Original toggles
	# ------------------------------------------------------------------

	def call_SwitchBetaTestState(self):
		checked = self.getE("#-beta-state", "checked")
		self.setConfig("mods", "beta_test", "1" if checked else "0")
		self.saveConfig()
		# Re-select the current shard to re-evaluate the domain (live <-> beta).
		# call_SelectShard contains the live->beta switching logic, updates
		# self.selected_domain in the installer, refreshes the UI, and triggers
		# a fresh checkNeedUpdate against the correct patch server.
		# This avoids the need to restart the launcher after toggling beta mode.
		installer = self.getModule("ryzom_installer")
		if installer.selected_shard:
			installer.call_SelectShard(installer.selected_shard)

	def call_SwitchDXVK(self):
		checked = self.getE("#-dxvk-state", "checked")
		file = self.downloadFile("https://github.com/doitsujin/dxvk/releases/download/v2.6/dxvk-2.6.tar.gz")
		if sys.maxsize > 2**32:
			dll = "dxvk-2.6/x64/d3d9.dll"
		else:
			dll = "dxvk-2.6/x32/d3d9.dll"
		with gzip.GzipFile(fileobj=io.BytesIO(file)) as f:
			tar = f.read()
		with tarfile.open(fileobj=io.BytesIO(tar)) as t:
			for m in t.getmembers():
				if m.name == dll:
					dll_file = t.extractfile(m)
					if not os.path.isdir("cache"):
						os.makedirs("cache")
					open("cache/d3d9.dll", "wb").write(dll_file.read())
		self.setConfig("mods", "dxvk", "1" if checked else "0")
		self.saveConfig()

	# ------------------------------------------------------------------
	# Maintenance helpers
	# ------------------------------------------------------------------

	def _clearDirectoryContents(self, directory):
		'''Delete everything inside `directory` but leave the directory itself.
		Returns (count, total_bytes) of items removed. Failures on individual
		entries are warned but do not abort the rest of the sweep.
		'''
		if not p.isdir(directory):
			return (0, 0)
		count = 0
		total_bytes = 0
		for entry in os.listdir(directory):
			full = p.join(directory, entry)
			try:
				if p.isfile(full) or p.islink(full):
					try:
						total_bytes += os.path.getsize(full)
					except OSError:
						pass
					os.remove(full)
					count += 1
				elif p.isdir(full):
					# Sum sizes before delete so the user gets a meaningful number.
					for root, _, files in os.walk(full):
						for f in files:
							try:
								total_bytes += os.path.getsize(p.join(root, f))
							except OSError:
								pass
					shutil.rmtree(full, ignore_errors=False)
					count += 1
			except Exception as e:
				self.warning("Could not delete {}: {}".format(full, e))
		return (count, total_bytes)

	def _formatSize(self, n):
		'''Tiny human-readable byte size — avoids dragging in humanize for one call.'''
		if n < 1024:
			return "{} B".format(n)
		x = float(n)
		for unit in ("KB", "MB", "GB", "TB"):
			x /= 1024.0
			if x < 1024:
				return "{:.1f} {}".format(x, unit)
		return "{:.1f} PB".format(x)

	def _showStatus(self, msg, warning=False, target="maintenance"):
		'''Display a status line under the given section ("maintenance" or "support").'''
		sid = "#-{}-status".format(target)
		try:
			self.showE(sid)
			self.setE(sid, msg)
			color = '"rgb(220, 100, 100)"' if warning else '"rgb(120, 200, 120)"'
			self.setupE(sid, "style.color", color)
		except Exception as e:
			# If the DOM bridge hiccups, at least keep a record in the log.
			self.warning("Could not update {} status: {}".format(target, e))
		self.log("[{}] {}".format(target, msg))

	# ------------------------------------------------------------------
	# Clear profile caches: <user_path>/<profile_folder>/cache/
	# ------------------------------------------------------------------

	def call_ClearProfileCache(self):
		'''Clear the per-profile `cache/` folder (texture/font cache regenerated
		automatically by the client) for every profile we know about.

		Profile folders are named "0", "1", "2", ... under getLocationUser().
		Only the contents are removed; the cache folder itself stays in place.
		'''
		cfg = self.getModule("ryzom_config_ini")
		user_path = cfg.getLocationUser()
		if not p.isdir(user_path):
			self._showStatus("User data folder not found: {}".format(user_path), warning=True)
			return

		# Collect every folder that looks like a profile (has a `cache` subdir
		# and/or appears in profileDirs). Belt and braces: stale or unregistered
		# profile folders should still be cleanable.
		folder_ids = set()
		try:
			if cfg.profileDirs:
				folder_ids.update(cfg.profileDirs.keys())
		except Exception:
			pass
		try:
			for entry in os.listdir(user_path):
				full = p.join(user_path, entry)
				if p.isdir(p.join(full, "cache")):
					folder_ids.add(entry)
		except OSError as e:
			self.warning("Could not enumerate profiles in {}: {}".format(user_path, e))

		if not folder_ids:
			self._showStatus("No profile cache folders found.", warning=True)
			return

		total_count = 0
		total_bytes = 0
		cleared = []
		for fid in sorted(folder_ids, key=lambda s: (len(str(s)), str(s))):
			cache_dir = p.join(user_path, str(fid), "cache")
			if not p.isdir(cache_dir):
				continue
			c, b = self._clearDirectoryContents(cache_dir)
			if c:
				cleared.append("{} ({})".format(fid, self._formatSize(b)))
			total_count += c
			total_bytes += b

		if total_count == 0:
			self._showStatus("Profile caches were already empty.")
		else:
			self._showStatus("Cleared {} item(s), {} freed — profiles: {}".format(
				total_count, self._formatSize(total_bytes), ", ".join(cleared)))

	# ------------------------------------------------------------------
	# Clear unpack folder per shard: <shard_path>/unpack/
	# ------------------------------------------------------------------

	def call_ClearUnpack(self, shard):
		'''Clear `<shard_path>/unpack/` for the named shard.

		`shard` arrives lowercased from the HTML button (e.g. "atys"); we
		resolve it to the configured shard key ("Atys") to look up the path.
		'''
		cfg = self.getModule("ryzom_config_ini")
		servers = cfg.getServersFromIni() or {}
		shard_key = next((s for s in servers if s.lower() == str(shard).lower()), None)
		if not shard_key:
			self._showStatus("Shard '{}' is not configured.".format(shard), warning=True)
			return

		shard_path = servers[shard_key]
		if not shard_path or not p.isdir(shard_path):
			self._showStatus("{}: install path missing ({})".format(shard_key, shard_path), warning=True)
			return

		unpack_dir = p.join(shard_path, "unpack")
		if not p.isdir(unpack_dir):
			self._showStatus("{}: nothing to clear (no unpack folder).".format(shard_key))
			return

		# Don't fight the patcher mid-flight — that would leave the shard in a
		# half-patched state that's much harder to recover from than just a
		# stale unpack dir.
		installer = self.getModule("ryzom_installer")
		if getattr(installer, "state", "") in ("checking", "updating"):
			self._showStatus(
				"Patcher is currently '{}' — please wait until it finishes.".format(installer.state),
				warning=True)
			return

		c, b = self._clearDirectoryContents(unpack_dir)

		# After wiping unpack, the next play needs a real re-check (the local
		# version marker lives inside that folder). Reset the patcher's
		# memoization so checkNeedUpdate doesn't early-return.
		try:
			installer.clientInstaller.checked_domain = ""
		except Exception as e:
			self.warning("Could not reset checked_domain: {}".format(e))

		if c == 0:
			self._showStatus("{}: unpack folder was already empty.".format(shard_key))
		else:
			self._showStatus("{}: cleared {} item(s), {} freed.".format(
				shard_key, c, self._formatSize(b)))

	# ------------------------------------------------------------------
	# Save support bundle to ~/ryztart_logs/<timestamp>.zip
	# ------------------------------------------------------------------

	# What we consider "interesting" inside each location. Patterns are
	# evaluated case-insensitively against the bare filename.
	#
	# Profile folders typically hold:
	#   - client.log              (runtime log of the Ryzom client)
	#   - nel_report_<ts>.log     (NeL engine crash report — possibly many)
	#   - webig_debug.log         (in-game web component debug)
	# Shard install folders typically hold:
	#   - <exe>_d3d9.log / dxvk_*.log / *_dxgi.log  (DXVK)
	# We also pick up *.txt nel_reports because some builds use that suffix.
	#
	# A per-file cap stops a runaway 2GB log from blowing the bundle. At that
	# point the support team should ask for the file directly anyway.
	_MAX_FILE_BYTES = 50 * 1024 * 1024  # 50 MB

	def _findLauncherLogs(self):
		'''Locate `output.log` and `errors.log` regardless of where the
		launcher was started from. They live next to ryztart.py at the
		install root, but the working directory at runtime is `app/`
		(kyss does os.chdir("app")), so we have to look in a few places.
		'''
		bases = []
		bases.append(os.getcwd())
		bases.append(p.abspath(".."))
		try:
			if sys.argv and sys.argv[0]:
				bases.append(p.dirname(p.abspath(sys.argv[0])))
		except Exception:
			pass
		seen = set()
		uniq_bases = []
		for b in bases:
			if b and b not in seen:
				seen.add(b)
				uniq_bases.append(b)

		found = []
		for name in ("output.log", "errors.log"):
			for base in uniq_bases:
				candidate = p.join(base, name)
				if p.isfile(candidate):
					found.append(p.abspath(candidate))
					break
		return found

	def _findContextFiles(self):
		'''Extra files to bundle for support context: kyss.cfg, setup.cfg, app.ini.'''
		extras = []
		candidates = [
			"kyss.cfg",
			"setup.cfg",
			p.join("data", "app.ini"),
			p.join("app", "data", "app.ini"),
		]
		for rel in candidates:
			for base in (".", ".."):
				path = p.abspath(p.join(base, rel))
				if p.isfile(path) and path not in extras:
					extras.append(path)
					break
		return extras

	def _isProfileLog(self, filename):
		'''Pattern test for files we want from a profile folder.'''
		low = filename.lower()
		if not (low.endswith(".log") or low.endswith(".txt")):
			return False
		if low == "client.log":
			return True
		if low == "webig_debug.log" or "webig" in low and low.endswith(".log"):
			return True
		if low.startswith("nel_report"):
			return True
		# Be a bit lenient with client log rotations like client_old.log.
		if low.startswith("client") and low.endswith(".log"):
			return True
		return False

	def _isShardLog(self, filename):
		'''Pattern test for files we want from a shard install folder.
		Mostly DXVK output. We deliberately keep this narrow so we don't
		sweep up the patcher's idx files or anything else.
		'''
		low = filename.lower()
		if not low.endswith(".log"):
			return False
		return ("d3d9" in low) or ("dxvk" in low) or ("dxgi" in low)

	def _collectMatching(self, directory, predicate):
		'''Return a list of (full_path, basename, size) for files in `directory`
		whose basename satisfies `predicate`. Hidden / oversized files are
		reported separately so the README can mention them.
		Returns: (kept, skipped_oversized)
		'''
		kept = []
		skipped = []
		if not p.isdir(directory):
			return (kept, skipped)
		try:
			names = os.listdir(directory)
		except OSError as e:
			self.warning("Could not list {}: {}".format(directory, e))
			return (kept, skipped)
		for name in sorted(names):
			full = p.join(directory, name)
			if not p.isfile(full):
				continue
			if not predicate(name):
				continue
			try:
				size = os.path.getsize(full)
			except OSError:
				continue
			if size > self._MAX_FILE_BYTES:
				skipped.append((full, name, size))
				continue
			kept.append((full, name, size))
		return (kept, skipped)

	def _profileFolderLabel(self, cfg, folder_id):
		'''Pretty name for a profile folder ("0" -> "0_Atys") if we can map
		it through profileDirs. Falls back to the bare ID otherwise.
		Sanitized for cross-platform path safety inside the zip.
		'''
		try:
			profiles = (cfg.profileDirs or {}).get(folder_id) \
					or (cfg.profileDirs or {}).get(str(folder_id))
			if profiles:
				shard = profiles[0][0]
				label = "{}_{}".format(folder_id, shard)
			else:
				label = str(folder_id)
		except Exception:
			label = str(folder_id)
		# Strip anything that would upset Windows / zip extractors.
		safe = "".join(c if (c.isalnum() or c in "-_.") else "_" for c in label)
		return safe or str(folder_id)

	def _buildReadme(self, kept, oversized, bundle_name):
		'''Compose the README that goes at the top of the zip.'''
		lines = [
			"Ryztart Support Bundle",
			"======================",
			"",
			"Bundle:      {}".format(bundle_name),
			"Created:     {}".format(datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
			"Platform:    {} ({})".format(platform.system(), platform.platform()),
			"Python:      {}".format(sys.version.split()[0]),
			"User home:   {}".format(p.expanduser("~")),
			"CWD at save: {}".format(os.getcwd()),
			"",
			"Files included ({}):".format(len(kept)),
		]
		if not kept:
			lines.append("  (none — see warning below)")
		else:
			for _src, arc, sz in kept:
				lines.append("  - {:<60} {}".format(arc, self._formatSize(sz)))

		if oversized:
			lines.append("")
			lines.append("Files SKIPPED (over {} per-file limit):".format(self._formatSize(self._MAX_FILE_BYTES)))
			for _src, arc, sz in oversized:
				lines.append("  - {:<60} {}".format(arc, self._formatSize(sz)))

		lines.append("")
		lines.append("---")
		lines.append("Generated by Ryztart launcher. Attach this entire .zip to")
		lines.append("your support ticket to give the team everything they need.")
		lines.append("")
		return "\n".join(lines)

	def call_SaveLogs(self):
		'''Bundle launcher logs + per-profile client/nel_report/webig logs +
		per-shard DXVK logs into a single .zip in ~/ryztart_logs/, then open
		the folder so the user can attach it to a support ticket.
		'''
		import zipfile

		home = p.expanduser("~")
		base_dir = p.join(home, "ryztart_logs")
		timestamp = datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
		bundle_name = "ryztart_support_bundle_{}".format(timestamp)
		zip_path = p.join(base_dir, "{}.zip".format(bundle_name))

		try:
			os.makedirs(base_dir, exist_ok=True)
		except Exception as e:
			self._showStatus("Could not create {}: {}".format(base_dir, e), warning=True, target="support")
			return

		# (full_path_on_disk, path_inside_zip, size_bytes)
		kept = []
		oversized = []

		def consider(full, arc, size):
			if size > self._MAX_FILE_BYTES:
				oversized.append((full, arc, size))
			else:
				kept.append((full, arc, size))

		# 1. Launcher logs and context (kyss.cfg, setup.cfg, app.ini).
		for src in self._findLauncherLogs() + self._findContextFiles():
			try:
				size = os.path.getsize(src)
			except OSError:
				continue
			arc = "{}/launcher/{}".format(bundle_name, p.basename(src))
			# Disambiguate same basename appearing twice (rare but possible
			# for app.ini found in both `data/` and `app/data/`).
			used = {a for _s, a, _z in kept + oversized}
			if arc in used:
				stem, ext = p.splitext(p.basename(src))
				i = 2
				while "{}/launcher/{}_{}{}".format(bundle_name, stem, i, ext) in used:
					i += 1
				arc = "{}/launcher/{}_{}{}".format(bundle_name, stem, i, ext)
			consider(src, arc, size)

		# 2. Per-profile logs (client.log, nel_report_*.log, webig_debug.log).
		cfg = self.getModule("ryzom_config_ini")
		try:
			# Make sure profileDirs is populated so we can label folders nicely.
			cfg.getProfilesFromIni()
		except Exception:
			pass
		user_path = cfg.getLocationUser() if cfg else None
		if user_path and p.isdir(user_path):
			try:
				profile_entries = sorted(os.listdir(user_path))
			except OSError as e:
				self.warning("Could not list {}: {}".format(user_path, e))
				profile_entries = []
			for entry in profile_entries:
				profile_dir = p.join(user_path, entry)
				if not p.isdir(profile_dir):
					continue
				files, skipped = self._collectMatching(profile_dir, self._isProfileLog)
				if not files and not skipped:
					continue
				label = self._profileFolderLabel(cfg, entry)
				for full, name, size in files:
					arc = "{}/profiles/{}/{}".format(bundle_name, label, name)
					consider(full, arc, size)
				for full, name, size in skipped:
					arc = "{}/profiles/{}/{}".format(bundle_name, label, name)
					oversized.append((full, arc, size))

		# 3. Per-shard logs (DXVK).
		try:
			servers = cfg.getServersFromIni() or {}
		except Exception:
			servers = {}
		for shard, shard_path in servers.items():
			if not shard_path or not p.isdir(shard_path):
				continue
			files, skipped = self._collectMatching(shard_path, self._isShardLog)
			for full, name, size in files:
				arc = "{}/shards/{}/{}".format(bundle_name, shard, name)
				consider(full, arc, size)
			for full, name, size in skipped:
				arc = "{}/shards/{}/{}".format(bundle_name, shard, name)
				oversized.append((full, arc, size))

		if not kept and not oversized:
			self._showStatus(
				"No log or crash files found anywhere — nothing to bundle.",
				warning=True, target="support")
			return

		# Build the ZIP. ZIP_DEFLATED is in stdlib and gives ~10x compression
		# on plain-text logs; that keeps the bundle small enough to attach to
		# a ticket without further effort.
		try:
			with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
				# README first so it shows up at the top of the listing.
				readme = self._buildReadme(kept, oversized, bundle_name)
				zf.writestr("{}/README.txt".format(bundle_name), readme)

				for src, arc, _sz in kept:
					try:
						zf.write(src, arc)
					except Exception as e:
						# A locked file on Windows or a file that vanished
						# between listing and reading shouldn't kill the
						# whole bundle — just note it and move on.
						self.warning("Could not archive {}: {}".format(src, e))
		except Exception as e:
			self._showStatus("Could not create ZIP: {}".format(e), warning=True, target="support")
			return

		try:
			final_size = os.path.getsize(zip_path)
		except OSError:
			final_size = 0

		summary = "Saved {} file(s) to ~/ryztart_logs/{}.zip ({})".format(
			len(kept), bundle_name, self._formatSize(final_size))
		if oversized:
			summary += "  •  {} file(s) skipped (oversized)".format(len(oversized))
		self._showStatus(summary, target="support")

		# Open the folder so the user can grab the .zip immediately.
		try:
			folder_url = cfg.posixPath(base_dir) if hasattr(cfg, "posixPath") else base_dir
			app_mod = self.getModule("app")
			if app_mod and hasattr(app_mod, "call_OpenFolder"):
				app_mod.call_OpenFolder(folder_url)
		except Exception as e:
			self.warning("Could not open log folder: {}".format(e))

	# ------------------------------------------------------------------
	# Setup
	# ------------------------------------------------------------------

	def setup(self):
		self.log("Setup Mods")
		values = {}
		values["beta_testing?"] = self.getConfig("mods", "beta_test") == "1"
		values["windows?"] = False
		if platform.system() == "Windows":
			values["windows?"] = True
			values["dxvk?"] = self.getConfig("mods", "dxvk") == "1"

		# Build per-shard list for the Clear Unpack buttons. Only render
		# buttons for shards the user actually has configured — no point
		# offering "Clear Yubo unpack" if Yubo isn't installed.
		try:
			cfg = self.getModule("ryzom_config_ini")
			servers = cfg.getServersFromIni() or {}
		except Exception as e:
			self.warning("Could not list shards for maintenance UI: {}".format(e))
			servers = {}

		shards_list = []
		# Stable, sensible order: Atys first, then dev/test/staging.
		preferred_order = ("Atys", "Yubo", "Gingo", "Rendor")
		ordered = [s for s in preferred_order if s in servers] + \
				  [s for s in servers if s not in preferred_order]
		for shard in ordered:
			shards_list.append({
				"shard_name":  shard,
				"shard_lower": shard.lower(),
				"shard_path":  servers[shard],
			})
		values["shards"] = shards_list
		values["has_shards?"] = len(shards_list) > 0

		html = self.getTemplateV2("main", values)
		self.setZone("main", html)
		KyssModule.setup(self)