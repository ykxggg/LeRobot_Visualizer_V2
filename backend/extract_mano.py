import pickle
import numpy as np
import json
import os

try:
    from scipy import sparse
    HAS_SCIPY = True
except ImportError:
    HAS_SCIPY = False


def extract_mano_model(pkl_path, output_dir, hand_name='right'):
    with open(pkl_path, 'rb') as f:
        dd = pickle.load(f, encoding='latin1')

    J_regressor = dd['J_regressor']
    if HAS_SCIPY and sparse.issparse(J_regressor):
        J_regressor = J_regressor.toarray()

    kintree = dd['kintree_table']

    model_data = {
        'v_template': np.asarray(dd['v_template']).tolist(),
        'f': np.asarray(dd['f']).tolist(),
        'weights': np.asarray(dd['weights']).tolist(),
        'posedirs': np.asarray(dd['posedirs']).tolist(),
        'shapedirs': np.asarray(dd['shapedirs']).tolist(),
        'J_regressor': np.asarray(J_regressor).tolist(),
        'kintree_table': kintree.tolist(),
    }

    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, f'MANO_{hand_name.upper()}.json')

    with open(output_path, 'w') as f:
        json.dump(model_data, f, separators=(',', ':'))

    size_mb = os.path.getsize(output_path) / (1024 * 1024)
    print(f"Saved: {output_path} ({size_mb:.1f} MB)")
    print(f"  Vertices: {len(model_data['v_template'])}")
    print(f"  Faces: {len(model_data['f'])}")
    print(f"  Joints: {kintree.shape[1]}")


if __name__ == '__main__':
    base_dir = r'C:\Users\admin\Downloads\mano_v1_2\mano_v1_2\models'
    script_dir = os.path.dirname(os.path.abspath(__file__))
    output_dir = os.path.join(script_dir, '..', 'frontend', 'public', 'models')

    extract_mano_model(os.path.join(base_dir, 'MANO_LEFT.pkl'), output_dir, 'left')
    extract_mano_model(os.path.join(base_dir, 'MANO_RIGHT.pkl'), output_dir, 'right')