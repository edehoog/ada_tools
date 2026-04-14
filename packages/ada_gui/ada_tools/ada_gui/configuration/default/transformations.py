ROBOT_PARAMS = {
	"new_parameter_1": {
		"stock_tray_name": "stock_tray",
		"index": [0],
		"concentration": {"value": 0, "units": "mg/mL"},
		"molar_weight": {"value": 0, "units": "mg"},
		"density": {"value": 0, "units": "g/cm^3"},
	},
	"new_parameter_2": {
		"stock_tray_name": "stock_tray",
		"index": [0],
		"concentration": {"value": 0, "units": "mg/mL"},
		"molar_weight": {"value": 0, "units": "mg"},
		"density": {"value": 0, "units": "g/cm^3"},
	},
	"new_parameter_3": {
		"stock_tray_name": "stock_tray",
		"index": [0],
		"concentration": {"value": 0, "units": "mg/mL"},
		"molar_weight": {"value": 0, "units": "mg"},
		"density": {"value": 0, "units": "g/cm^3"},
	},
	"new_parameter_4": {
		"stock_tray_name": "stock_tray",
		"index": [0],
		"concentration": {"value": 0, "units": "mg/mL"},
		"molar_weight": {"value": 0, "units": "mg"},
		"density": {"value": 0, "units": "g/cm^3"},
	},
}

OPTIMIZER_PARAMS = {
	"x0": {
		"display_name": "",
		"minimum": 0,
		"maximum": 1,
	},
	"x1": {
		"display_name": "",
		"minimum": 0,
		"maximum": 1,
	},
	"x2": {
		"display_name": "",
		"minimum": 0,
		"maximum": 1,
	},
	"x3": {
		"display_name": "",
		"minimum": 0,
		"maximum": 1,
	},
	"x4": {
		"display_name": "",
		"minimum": 0,
		"maximum": 1,
	},
}


# constants
new_parameter_1_concentration = 0 #mg/mL#
new_parameter_1_molar_weight = 0 #mg#
new_parameter_1_density = 0 #g/cm^3#
new_parameter_2_concentration = 0 #mg/mL#
new_parameter_2_molar_weight = 0 #mg#
new_parameter_2_density = 0 #g/cm^3#
new_parameter_3_concentration = 0 #mg/mL#
new_parameter_3_molar_weight = 0 #mg#
new_parameter_3_density = 0 #g/cm^3#
new_parameter_4_concentration = 0 #mg/mL#
new_parameter_4_molar_weight = 0 #mg#
new_parameter_4_density = 0 #g/cm^3#

def forward_transformations(x0, x1, x2, x3, x4, ):
	test = 5
	test2= 6
	return {
	"new_parameter_1": None,
	"new_parameter_2": None,
	"new_parameter_3": None,
	}

def reverse_transformations(new_parameter_1, new_parameter_2, new_parameter_3, new_parameter_4, x0, x1, x2, x3, x4, ):
	pass