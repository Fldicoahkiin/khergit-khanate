import numpy as np
def gauss1d(a, sigma, wrap=True):
    n = int(sigma*4)+1; k = np.exp(-.5*(np.arange(-n, n+1)/sigma)**2); k /= k.sum(); p = np.pad(np.asarray(a, float), n, mode='wrap' if wrap else 'edge'); return np.convolve(p, k, 'valid')
