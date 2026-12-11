import openmc
from datetime import datetime
import os
from matplotlib import pyplot as plt
import numpy as np

# Report on Lady Godiva
# https://digital.library.unt.edu/ark:/67531/metadc1257721/m2/1/high_res_d/metadc1257721.pdf

## Direct parameters from reprt
EM_235 = 0.9371
EM_234 = 0.01
EM_238 = 1 - (EM_235 + EM_234)
print(f"U238 fraction: {EM_238} mass")
# RHO_GCC = 18.71 # g / cc, notably lower than normal oralloy? (18.81 g/cc)
RHO_GCC = 88.71 # g / cc, notably lower than normal oralloy? (18.81 g/cc)
R_CM = 8.73 # Notably, did NOT actually achieve a perfect sphere
# R_CM = 16

## References, not used directly in defintion
M_REAL_KG = 52.2
M_IDEAL_KG = 52.25 # If perfectly spherical
PI = 3.141592653
V_model = (4/3) * PI * (R_CM**3) 
M_model = V_model * RHO_GCC / 1000
print(f"Model mass estimate: {M_model} kg, from real mass of {M_REAL_KG} kg")
rho_masslock_sphere = M_REAL_KG * 1000 / V_model
print(f"Densiy using ideal sphere mass: {rho_masslock_sphere} g/cc")
# exit()


## Material Definition

god_mat = openmc.Material(name='godiva_alloy')
god_mat.add_nuclide('U235', EM_235, percent_type='wo')
god_mat.add_nuclide('U234', EM_234, percent_type='wo')
god_mat.add_nuclide('U238', EM_238, percent_type='wo')
god_mat.set_density('g/cm3', RHO_GCC)

water = openmc.Material(name='water')
water.add_nuclide('H1', 2.0)
water.add_nuclide('O16', 1.0)
water.add_s_alpha_beta('c_H_in_H2O')
water.set_density('g/cm3', 1.0)

heavy_water = openmc.Material(name='heavy_water')
heavy_water.add_nuclide('H2', 2.0)
heavy_water.add_nuclide('O16', 1.0)
heavy_water.add_s_alpha_beta('c_D_in_D2O')
heavy_water.set_density('g/cm3', 1.1)

beryllium = openmc.Material(name='beryllium')
beryllium.add_nuclide('Be9', 1.0)
beryllium.set_density('g/cm3', 2.0)

graphite = openmc.Material(name='graphite')
graphite.set_density('g/cm3', 1.1995)
graphite.add_element('C', 1.0)
graphite.add_s_alpha_beta('c_Graphite')

materials = openmc.Materials([god_mat, graphite])
# print(f"Materals: {[m for m in  materials]}")


## Geometry Construction
model = openmc.Model()

pitch = (R_CM + 4) * 2 # CM
left = openmc.XPlane(-pitch / 2, boundary_type="vacuum")
right = openmc.XPlane(pitch / 2, boundary_type="vacuum")
front = openmc.YPlane(-pitch / 2, boundary_type="vacuum")
back = openmc.YPlane(pitch / 2, boundary_type="vacuum")
top = openmc.ZPlane(pitch/2, boundary_type='vacuum')
bottom = openmc.ZPlane(-pitch/2, boundary_type='vacuum')

sphere = openmc.Sphere(r=R_CM)
inner_sphere = openmc.Sphere(r=R_CM*0.85)
core_region = -sphere & +inner_sphere
outside_region = +bottom & -top & +left & -right & +front & -back & +sphere



surroundings = openmc.Cell()
surroundings.fill = graphite
surroundings.region = outside_region

core = openmc.Cell()
core.fill = god_mat
core.region = core_region

inner = openmc.Cell()
inner.fill = None
inner.region = -inner_sphere

root_universe = openmc.Universe(cells=(core,surroundings, inner))
# root_universe = openmc.Universe(cells=(core,surroundings))
model.geometry = openmc.Geometry(root_universe)
source = openmc.IndependentSource(space=openmc.stats.Point((0.95*R_CM,0,0)))
model.settings.source = source
model.settings.batches = 400
model.settings.inactive = 200
model.settings.particles = 10000


model.export_to_xml()
# OUTPUT_BASE = 'out/godiva_out_'
# date_output = lambda: f"{OUTPUT_BASE}{datetime.today().strftime('%Y-%m-%d')}.h5"

# Mesh definition
# mesh = openmc.RegularMesh()
# mesh.lower_left = (-pitch/2, -pitch/2, -pitch/2)
# mesh.upper_right = (pitch/2, pitch/2, pitch/2)
# mesh.dimension = (50, 50, 50)
# mesh_filter = openmc.MeshFilter(mesh)
# heat = openmc.Tally()
# heat.scores = ['kappa-fission']
# heat.filters = [mesh_filter]
# model.tallies += [heat]
# 
# model.tallies.export_to_xml()

## Spherical mesh
# N_RAD = 10
# N_ANG = 16
# PI = 3.141592653589793
# sp_mesh = openmc.SphericalMesh(np.linspace(0,R_CM, N_RAD+1))
# sp_mesh.origin = (0,0,0)
# # sp_mesh.r_grid = 
# sp_mesh.phi_grid = np.linspace(0,2*PI, 2*N_ANG+1)
# sp_mesh.theta_grid = np.linspace(0, PI, N_ANG+1)
# sp_filter = openmc.MeshFilter(sp_mesh)
# flux = openmc.Tally(name='flux_tally')
# flux.scores = ['flux']
# flux.filters = [sp_filter]
# model.tallies += [flux] 





# statepoint = model.run()
# output_path = date_output()
# os.rename(statepoint, output_path)
# with openmc.StatePoint(output_path) as sp:
#     keff = sp.keff
#     print(f"keff found: {keff}")
#     mesh_tally_out = sp.get_tally(id=heat.id)
#     flux_tally_out = sp.get_tally(name='flux_tally')
# 
# tally = mesh_tally_out.get_values().reshape(mesh.dimension)
# flux_tally = flux_tally_out
# flux_filter = flux_tally.find_filter(openmc.MeshFilter)
# flux_mesh = flux_filter.mesh
# flux_data = flux_tally.get_reshaped_data().squeeze()
# flux_mesh.write_data_to_vtk(f'{OUTPUT_BASE}flux.vtk', datasets={'flux':flux_data})
# # print(tally.)
# plt.figure()
# hp = pitch/2
# nz = tally.shape[2]
# 
# img = plt.imshow(tally[:,:,int(nz*(0.9))]/1000, extent=[-hp, hp, -hp, hp])
# plt.colorbar(img).set_label("Recoverable Fission Energy (keV / source particle)")
# plt.xlabel("x (cm)")
# plt.ylabel("y (cm)")
# plt.show()


##  =======================>     TIMING STATISTICS     <=======================

#  Total time for initialization     = 3.4057e-01 seconds
#    Reading cross sections          = 3.1539e-01 seconds
#  Total time in simulation          = 4.5000e+01 seconds
#    Time in transport only          = 3.9631e+01 seconds
#    Time in inactive batches        = 1.1679e+01 seconds
#    Time in active batches          = 3.3321e+01 seconds
#    Time synchronizing fission bank = 3.5382e+00 seconds
#      Sampling source sites         = 3.1781e+00 seconds
#      SEND/RECV source sites        = 3.5678e-01 seconds
#    Time accumulating tallies       = 5.2327e-01 seconds
#    Time writing statepoints        = 3.5698e-02 seconds
#  Total time for finalization       = 1.2027e-01 seconds
#  Total time elapsed                = 4.5506e+01 seconds
#  Calculation Rate (inactive)       = 1.71244e+06 particles/second
#  Calculation Rate (active)         = 600218 particles/second

#  ============================>     RESULTS     <============================

#  k-effective (Collision)     = 0.99766 +/- 0.00023
#  k-effective (Track-length)  = 0.99766 +/- 0.00020
#  k-effective (Absorption)    = 0.99783 +/- 0.00026
#  Combined k-effective        = 0.99773 +/- 0.00015
#  Leakage Fraction            = 0.57061 +/- 0.00011

# keff found: 0.99773+/-0.00015

