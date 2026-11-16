from types import SimpleNamespace

audio_config = SimpleNamespace(
    base_path="assets/audio",
    sr=44100,
    mono=True,
    block_size=100,  # in ms
    block_ranges=[0, 1, 40, 80, 120, 160, 200],
    hash_bit_length=4,
)


class FingerprintPipeline:
    def __init__(self):
        pass

    def read_audio(self, file_name, file_path):
        import librosa as lr
        audio_content, _ = lr.load(file_path + "/" + file_name, sr=audio_config.sr)
        block_count = int(
            len(audio_content) * (1000 / 100) / audio_config.sr
        )  # as 1000ms -> 1sec
        per_block_length = audio_config.sr * audio_config.block_size / 1000
        blocks = []

        for idx in range(block_count):
            start_idx = int(per_block_length * idx)
            end_idx = int(per_block_length * (idx + 1))
            blocks.append(audio_content[start_idx:end_idx])

        return blocks

    def fourier_transform(self, audio_blocks):
        import numpy as np
        dft_transformed = []
        for block in audio_blocks:
            _fft_res_arr = np.abs(np.fft.fft(block))
            dft_transformed.append(_fft_res_arr)

        return dft_transformed

    def complex_eval(self, complex_matrix):
        eval_arr = []
        for cmplex_arr in complex_matrix:
            tmp_array = []
            for sv in cmplex_arr:
                sv_bar = complex(sv.real, -sv.imag)
                tmp_array.append((sv * sv_bar).real)
                tmp_array.sort()
            eval_arr.append(tmp_array)

        return eval_arr

    def get_range_max(self, audio_blocks):
        positive_range = audio_config.block_ranges

        prv_matrix = []

        for ab_idx, audio_block in enumerate(audio_blocks):
            # creating an array with length 12 and all element filled with -1
            positive_range_values = [-1] * len(positive_range)
            for sv in audio_block:
                for idx, pr in enumerate(positive_range):
                    if (idx + 1) < len(positive_range):
                        min_lim_for_sv = positive_range[idx + 1]
                    else:
                        # a random maximum range to allow 250 to infinity in the last container.
                        min_lim_for_sv = 1e9
                    if (sv > pr) and (sv < min_lim_for_sv):
                        if positive_range_values[idx] < pr:
                            positive_range_values[idx] = sv

            prv_matrix.append(positive_range_values)
        return prv_matrix

    def hash_function(self, audio_blocks):
        pos_r = [0, 1, 40, 80, 120, 160, 200]
        bit_length = audio_config.hash_bit_length

        def division_size(r_min, r_max):
            return (r_max - r_min) / (2 ** bit_length)

        hashed_vals = []

        for s_block in audio_blocks:
            blck_hashes = ["0"] * len(pos_r)
            for sv in s_block:
                for idx, rng_lr in enumerate(pos_r):
                    if (idx + 1) < len(pos_r):
                        min_lim_for_sv = pos_r[idx + 1]
                    else:
                        # a random maximum range to allow 250 to infinity in the last container.
                        min_lim_for_sv = 1000
                    if (sv >= rng_lr) and (sv < min_lim_for_sv):
                        b_h = (sv - rng_lr) / division_size(rng_lr, min_lim_for_sv)
                        b_h = hex(int(b_h))
                        blck_hashes[idx] = b_h[2:]
            hashed_vals.append(blck_hashes)
        return hashed_vals

    def fingerprint(self, file_name, file_path=audio_config.base_path):
        audio_blocks = self.read_audio(file_name=file_name, file_path=file_path)
        audio_blocks = self.fourier_transform(audio_blocks=audio_blocks)
        fingerprints = self.get_range_max(audio_blocks)
        hashes = self.hash_function(fingerprints)

        return hashes

    # ---- helpers for database storage and matching ----

    @staticmethod
    def block_to_int(block_hashes):
        """Combine the per-block hex codes into a single stable integer hash."""
        combined = "".join(str(h) for h in block_hashes)
        value = 0
        for ch in combined:
            try:
                digit = int(ch, 16)
            except ValueError:
                digit = 0
            value = (value * 16 + digit) & 0xFFFFFFFFFFFFFFFF
        return value

    def fingerprint_hashes(self, file_name, file_path=audio_config.base_path):
        """Return a list of (second_index, integer_hash) for a given audio file.

        Used both to index a song into the database and to match a query clip.
        """
        hashes = self.fingerprint(file_name=file_name, file_path=file_path)
        result = []
        for sec_idx, block_hashes in enumerate(hashes):
            result.append((sec_idx, self.block_to_int(block_hashes)))
        return result
