# Controls the actions of the robot
control_config = {
	# data options, primarily for testing purposes
	"CAMPAIGN": {
		"DESCRIPTION": "",
		"OWNER": "",
		"OPTIMIZER": {
			"Phoenics": {
				"batch_size": 2,
				"lambda_bounds": [-0.5, 1],
				"num_inference_iterations": 99,
				"num_acquisition_samples": 99,
			},
		},
		"DATA_PROCESSING": {
			"response": "linear",
			"objective": "",
		},
		"CONTINUE_CAMPAIGN": "",
	},
	"EMULATE": {
		"CONDUCTIVITY": False,
		"SPECTROMETRY": False,
		"FLIR_CAMERA": False,
		"WEIGH": False,
		"ARDUINO": False,
	},
	"MONITORING": {
		"RECORD_VIDEO": False,
		"STREAM_VIDEO": False,
		"MONGODB": False,
	},
	"CONTROL": {
		# Order is important for some operations!
	},
}
parameter_config = {
	"ANNEALING": {
		"TIME": {
			"VALUE": 0,
		},
	}
}
