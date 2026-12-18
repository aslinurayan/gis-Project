"""
Spatial (block) cross-validation.

Neighbouring parcels have similar prices (spatial autocorrelation). With a
random K-fold split, a test parcel usually has a training parcel a few hundred
metres away, so the model looks better than it is when it has to predict a
place it has not seen. Spatial block CV (Roberts et al., 2017, Ecography 40:
913-929; Valavi et al., 2019, Methods Ecol. Evol. 10: 225-232) assigns every
point to a square block of ``block_size`` metres and keeps whole blocks
together in either the training or the test fold.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupKFold, GroupShuffleSplit, KFold

from . import config as C


def block_ids(x: np.ndarray, y: np.ndarray, block_size: float = C.SPATIAL_BLOCK_SIZE_M) -> np.ndarray:
    """Integer id of the square block that contains each (x, y) in metres."""
    bx = np.floor(np.asarray(x) / block_size).astype(np.int64)
    by = np.floor(np.asarray(y) / block_size).astype(np.int64)
    _, ids = np.unique(np.c_[bx, by], axis=0, return_inverse=True)
    return ids.ravel()


def effective_block_size(x, y, n_folds: int, block_size: float = C.SPATIAL_BLOCK_SIZE_M) -> float:
    """Shrink the block size if there are too few blocks for the requested folds."""
    size = block_size
    while len(np.unique(block_ids(x, y, size))) < max(2 * n_folds, 6) and size > 250:
        size /= 2
    return size


def spatial_folds(x, y, n_folds: int = C.N_SPATIAL_FOLDS, block_size: float = C.SPATIAL_BLOCK_SIZE_M,
                  seed: int = C.RANDOM_STATE):
    """List of (train_idx, test_idx) tuples for spatial block CV.

    Blocks are shuffled before they are grouped into folds so that each fold
    gets blocks from all over the study area.
    """
    size = effective_block_size(x, y, n_folds, block_size)
    groups = block_ids(x, y, size)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(groups.max() + 1)
    groups = perm[groups]
    gkf = GroupKFold(n_splits=n_folds)
    return list(gkf.split(np.zeros(len(groups)), groups=groups)), size


def random_folds(n: int, n_folds: int = C.N_SPATIAL_FOLDS, seed: int = C.RANDOM_STATE):
    """Ordinary random K-fold, only used to show how optimistic it is."""
    return list(KFold(n_splits=n_folds, shuffle=True, random_state=seed).split(np.zeros(n)))


def spatial_train_test_split(x, y, test_fraction: float = C.TEST_BLOCK_FRACTION,
                             block_size: float = C.SPATIAL_BLOCK_SIZE_M, seed: int = C.RANDOM_STATE):
    """Hold out whole spatial blocks as a final test set."""
    size = effective_block_size(x, y, 5, block_size)
    groups = block_ids(x, y, size)
    gss = GroupShuffleSplit(n_splits=1, test_size=test_fraction, random_state=seed)
    train_idx, test_idx = next(gss.split(np.zeros(len(groups)), groups=groups))
    return train_idx, test_idx, size


def fold_table(x, y, folds) -> pd.DataFrame:
    """One row per point with its CV fold number (for maps in the report)."""
    fold = np.full(len(x), -1)
    for k, (_, te) in enumerate(folds):
        fold[te] = k + 1
    return pd.DataFrame({"x": x, "y": y, "fold": fold})
