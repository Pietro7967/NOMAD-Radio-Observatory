"""Physical constants used by the pipeline."""

C_M_S = 299_792_458.0                 # speed of light, m/s
C_KM_S = C_M_S / 1000.0
HI_REST_FREQ_HZ = 1_420_405_751.768   # H I hyperfine rest frequency, Hz
K_B = 1.380649e-23                    # Boltzmann constant, J/K
H_PLANCK = 6.62607015e-34             # Planck constant, J s
M_H = 1.6735575e-27                   # hydrogen atom mass, kg
# N_HI [cm^-2] = HI_COLUMN_COEFF * integral(T_B dv)  [K km/s], optically thin limit
HI_COLUMN_COEFF = 1.823e18
