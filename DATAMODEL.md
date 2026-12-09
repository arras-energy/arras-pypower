# `pypower` data model

Classes of the `pypower` module and their published properties, generated from `DATAMODEL.json` by `.github/datamodel.py`; don't edit this file, run `python3 .github/datamodel.py` instead.

Members are `type name [unit]`; an `object` property shows the class it refers to as `object~class~` when it refers to one class. Solid arrows are published inheritance (gridlabd `PT_INHERIT`): the class has its parent's properties. Dotted arrows are `object` properties that refer to another class of the module shown in the same diagram, labeled with the names of those properties. A parent class shown without members is drawn in full in another diagram. `DATAMODEL.json` has the keywords, flags, defaults, and descriptions.

## Overview

All the classes, with inheritance and references, without their members.

```mermaid
classDiagram
    direction LR
    class bus
    class branch
    class dcline
    class gen
    class gencost
    class geodata
    class load
    class powerplant
    class powerline
    class relay
    class scada
    class shunt
    class transformer
    class weather
    class capacitor
    class condenser
    class dclinecost
    class switch
    branch ..> bus : from to
    dcline ..> bus : from to
    powerplant ..> weather : weather
    shunt ..> bus : remote_bus
```

## Classes

The classes with their published properties.

```mermaid
classDiagram
    direction LR
    class bus {
        int32 bus_i
        complex S [MVA]
        enumeration type
        double Pd [MW]
        double Qd [MVAr]
        double Gs [MW]
        double Bs [MVAr]
        int32 area
        double baseKV [kV]
        double Vm [pu.kV]
        double Va [deg]
        int32 zone
        double Vmax [pu.kV]
        double Vmin [pu.kV]
        double lam_P
        double lam_Q
        double mu_Vmax
        double mu_Vmin
        char1024 weather_file
        char1024 weather_variables
        double weather_resolution [s]
        double Sn [W/m^2]
        double Sh [W/m^2]
        double Sg [W/m^2]
        double Wd [deg]
        double Ws [m/2]
        double Td [degC]
        double Tw [degC]
        double RH [%]
        double PW [in]
        double HI [degF]
        char1024 weather_sensitivity
    }
    class branch {
        object~bus~ from
        object~bus~ to
        int32 fbus
        int32 tbus
        double r [pu.Ohm]
        double x [pu.Ohm]
        double b [pu.S]
        double rateA [MVA]
        double rateB [MVA]
        double rateC [MVA]
        double ratio [pu]
        double angle [deg]
        enumeration status
        double angmin [deg]
        double angmax [deg]
        complex current [A]
        double loss [MW]
        double mu_sfrom
        double mu_sto
        double mu_angmin
        double mu_angmax
    }
    class dcline {
        object~bus~ from
        object~bus~ to
        int32 fbus
        int32 tbus
        enumeration status
        complex Sfrom [MVA]
        complex Sto [MVA]
        double Vfrom [pu.V]
        double Vto [pu.V]
        double Pmin [MW]
        double Pmax [MW]
        double Qminf [MVAr]
        double Qmaxf [MVAr]
        double Qmint [MVAr]
        double Qmaxt [MVAr]
        double loss0 [MW]
        double loss1 [MW/MW]
        double mu_Pmin [$/MW]
        double mu_Pmax [$/MW]
        double mu_Qminf [$/MW]
        double mu_Qmaxf [$/MW]
        double mu_Qmint [$/MW]
        double mu_Qmaxt [$/MW]
        enumeration control
        complex flow_from [MVA]
        complex flow_to [MVA]
    }
    class gen {
        int32 bus
        double Pg [MW]
        double Qg [MVAr]
        double Qmax [MVAr]
        double Qmin [MVAr]
        double Vg [pu.kV]
        double mBase [MVA]
        enumeration status
        double Pmax [MW]
        double Pmin [MW]
        double Pc1 [MW]
        double Pc2 [MW]
        double Qc1min [MVAr]
        double Qc1max [MVAr]
        double Qc2min [MVAr]
        double Qc2max [MVAr]
        double ramp_agc [MW/min]
        double ramp_10 [MW]
        double ramp_30 [MW]
        double ramp_q [MVAr/min]
        double apf
        double mu_Pmax [pu./MW]
        double mu_Pmin [pu./MW]
        double mu_Qmax [pu./MVAr]
        double mu_Qmin [pu./MVAr]
    }
    class gencost {
        enumeration model
        double startup [$]
        double shutdown [$]
        char1024 costs
        double cost [$/h]
    }
    class geodata {
        char1024 file
        char1024 target
        double scale [pu]
    }
    class load {
        complex S [MVA]
        complex Z [MVA]
        complex I [MVA]
        complex P [MVA]
        complex V [pu.V]
        double Vn [kV]
        enumeration status
        double response [pu]
        char256 controller
    }
    class powerplant {
        char32 city
        char32 county
        char32 state
        char32 zipcode
        char32 country
        char32 naics_code
        char256 naics_description
        char32 plant_code
        set generator
        set fuel
        enumeration status
        double operating_capacity [MW]
        double summer_capacity [MW]
        double winter_capacity [MW]
        double capacity_factor [pu]
        char256 substation_1
        char256 substation_2
        double storage_capacity [MWh]
        double charging_capacity [MW]
        double storage_efficiency [pu]
        double state_of_charge [pu]
        complex S [MVA]
        char256 controller
        double startup_cost [$]
        double shutdown_cost [$]
        double fixed_cost [$/h]
        double variable_cost [$/MWh]
        double scarcity_cost [$/MW^2/h]
        double energy_rate [MWh/unit]
        double ramp_rate [MW/min]
        double total_cost [$]
        double emissions_rate [tonne/MWh]
        double total_emissions [tonne]
        double Pg [MW]
        double Qg [MW]
        double Tnominal [degC]
        double derating [pu/degC]
        double Tcutoff [degC]
        object~weather~ weather
    }
    class powerline {
        double length [mile]
        complex impedance [Ohm/mile]
        double susceptance [S/mile]
        enumeration status
        enumeration composition
    }
    class relay {
        enumeration status
        char256 controller
    }
    class scada {
        method point
        bool write
        bool record
    }
    class shunt {
        enumeration control_mode
        enumeration status
        enumeration input
        enumeration output
        double voltage_high
        double voltage_low
        object~bus~ remote_bus
        double admittance [MVAr]
        int32 steps_1
        double admittance_1 [MVAr]
        int32 steps_2
        double admittance_2 [MVAr]
        int32 steps_3
        double admittance_3 [MVAr]
        int32 steps_4
        double admittance_4 [MVAr]
        int32 steps_5
        double admittance_5 [MVAr]
        int32 steps_6
        double admittance_6 [MVAr]
        int32 steps_7
        double admittance_7 [MVAr]
        int32 steps_8
        double admittance_8 [MVAr]
        double dwell_time [s]
        double control_gain [MVAr/pu.V]
    }
    class transformer {
        complex impedance [Ohm]
        double susceptance [S]
        double rated_power [MVA]
        double tap_ratio [pu]
        double phase_shift [deg]
        enumeration status
    }
    class weather {
        char1024 file
        char1024 variables
        double resolution [s]
        double Sn [W/m^2]
        double Sh [W/m^2]
        double Sg [W/m^2]
        double Wd [deg]
        double Ws [m/s]
        double Td [degC]
        double Tw [degC]
        double RH [%]
        double PW [in]
        double HI [degF]
    }
    class capacitor {
        enumeration status
        enumeration control
        int32 steps
        double step_size [MVAr]
        int32 position
        double voltage_low [pu]
        double voltage_high [pu]
        double dwell_time [s]
        double Q [MVAr]
        int32 operations
    }
    class condenser {
        enumeration status
        double rated_power [MVAr]
        double minimum_power [MVAr]
        double voltage_setpoint [pu]
        double losses [MW]
        double Q [MVAr]
        double reactive_energy [MVAr*h]
    }
    class dclinecost {
        enumeration model
        double startup [$]
        double shutdown [$]
        char1024 costs
        double cost [$/h]
    }
    class switch {
        enumeration status
        complex current [A]
        int32 operations
    }
    branch ..> bus : from to
    dcline ..> bus : from to
    powerplant ..> weather : weather
    shunt ..> bus : remote_bus
```
