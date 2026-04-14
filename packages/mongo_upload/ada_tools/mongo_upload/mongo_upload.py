import re
import logging
from ada_database.mongo import SaveData, UpdateData
from ada_database.configuration import AdaMongo
import ada_tools.mongo_upload.helper_functions as hf
import os
from PIL import Image
from pprint import pprint

logger = logging.getLogger(__name__)

FOLDER_STRUCTURE = ''

# use stars to denote parts of the name that might change from one file to another
# COMPLETE_SAMPLE = {
#     'zippleback': {
#         'sensor': ['***-pressure-slide_handler.csv', '***-pressure-spin_coater.csv', '***-temperature-oven.csv'],
#         'spectroscopy': ['***-uvvis-_r-pos_*.csv', '***-uvvis-_t-pos_*.csv', '***-uvvis-blank_r-pos_*.csv',
#                          '***-uvvis-blank_t-pos_*.csv',
#                          '***-uvvis-_r-pos_*.json', '***-uvvis-_t-pos_*.json', '***-uvvis-blank_r-pos_*.json',
#                          '***-uvvis-blank_t-pos_*.json'],
#         'conductivity': ['***-conductivity-pos_*.csv'],
#         'profilometer': ['profilometer_data_pos_*_processed.csv'],
#         'images': ['***-flir_image-pos_*.jpg', '***-flir_image-pos_*.json', 'processed_image_s*_m*.jpg',
#                    'processed_image_s*_m***.jpg'],
#         'generic': ['sample_parameters.json'],
#         'position_identifier': ['pos_']
#     },
#     'bismuth': {
#         'images': ['image.jpg', 'processed_image_s*_m*.jpeg'],
#         'generic': ['sample_aggregate.csv', 'sample_parameters.json', 'angular_velocity_profile.csv']
#     }
# }

COMPLETE_SAMPLE = {
    'zippleback': {
        'sensor': ['***-pressure-slide_handler.csv', '***-pressure-spin_coater.csv'],
        'spectroscopy': ['***-uvvis-_r-pos_*.csv', '***-uvvis-_t-pos_*.csv', '***-uvvis-blank_r-pos_*.csv',
                         '***-uvvis-blank_t-pos_*.csv',
                         '***-uvvis-_r-pos_*.json', '***-uvvis-_t-pos_*.json', '***-uvvis-blank_r-pos_*.json',
                         '***-uvvis-blank_t-pos_*.json'],
        'conductivity': ['***-conductivity-pos_*.csv'],
        'images': ['***-flir_image-pos_*.jpg', '***-flir_image-pos_*.json', "************************_pd_map.png",
                   "microscope_image_*.*_*.*_BF.json",
                   "microscope_image_-*.*_*.*_BF.json",
                   "microscope_image_*.*_-*.*_BF.json",
                   "microscope_image_-*.*_-*.*_BF.json",
                   "microscope_image_*.*_*.*_BF.png",
                   "microscope_image_-*.*_*.*_BF.png",
                   "microscope_image_*.*_-*.*_BF.png",
                   "microscope_image_-*.*_-*.*_BF.png",
                   "microscope_image_*.*_*.*_DF.json",
                   "microscope_image_-*.*_*.*_DF.json",
                   "microscope_image_*.*_-*.*_DF.json",
                   "microscope_image_-*.*_-*.*_DF.json",
                   "microscope_image_*.*_*.*_DF.png",
                   "microscope_image_-*.*_*.*_DF.png",
                   "microscope_image_*.*_-*.*_DF.png",
                   "microscope_image_-*.*_-*.*_DF.png", ],
        # 'profilometry': ['***-profilometry-pos_*.csv'],
        'generic': ['sample_aggregate.csv', 'aggregate_pseudomobility.csv', 'sample_parameters.json'],
        'position_identifier': ['pos_']
    }
}


class MongoUpload:
    def __init__(self, upload, mongo, **kwargs):
        # sets whether we actually upload
        self.upload = upload
        self.mongo = mongo
        self.logger = logger.getChild(self.__class__.__name__)

        # kwargs for saving to the database with all data
        self.kwargs = kwargs

        # record campaign
        self.campaign_path = None
        self.robot = None
        self.experiment = None
        for k, v in self.kwargs.items():
            if k == 'campaign_path':
                self.campaign_path = v
                continue
            if k == 'robot':
                self.robot = v
            if k == 'experiment':
                self.experiment = v

        del self.kwargs['campaign_path']
        self.kwargs['campaign'] = os.path.basename(self.campaign_path)

        if self.campaign_path is None:
            raise ValueError('Campaign path is required')

        if self.robot is None:
            raise ValueError('Robot name is required')

        if self.experiment is None:
            raise ValueError('Experiment name is required')

    def save_data(self, **kwargs):
        if self.upload:
            SaveData(
                **kwargs,
                **self.kwargs,  # adds campaign wide defaults
            )

    def update_data(self, **kwargs):
        if self.upload:
            UpdateData(
                **kwargs,
                **self.kwargs,  # adds campaign wide defaults
            )

    def generic(self, sample, paths, check_existence=False):
        """
        Uploads a csv and sets a measurement_type equal to the name of the file
        :param sample:
        :param paths:
        :return:
        """
        if self.upload:
            paths = [str(x) for x in paths]
            uploaded = False

            measures = []
            for path in paths:
                measurement_type, _ = os.path.splitext(os.path.basename(path))
                if not self._check_if_file_exists(path, sample, check_existence):
                    uploaded = True
                    measures.append(measurement_type)
                    self.save_data(
                        sample=sample,
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")

                    uploaded = True
                    measures.append(measurement_type)
                    self.update_data(
                        sample=sample,
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: uploaded measurement_type: {measurement_type}, "
                                  f"sample:{sample}, measurements:{set(measures)}, to database")

    def spectroscopy(self, sample, paths, annealed=True, check_existence=False):
        if self.upload:
            # for converting pathlib paths
            paths = [str(x) for x in paths]
            uploaded = False

            measurement_type = "spectroscopy"
            measures = []
            for i, path in enumerate(paths):

                uploaded = True
                metadata = dict(blank=False)
                measurement = self._get_position(path)
                metadata['position'] = measurement
                metadata['annealed'] = annealed
                measures.append(measurement)

                if not self._check_if_file_exists(path, sample, check_existence):

                    if '_t-' in path:
                        metadata['type'] = 'transmission'
                    if '_r-' in path:
                        metadata['type'] = 'reflection'
                    if 'blank' in path:
                        metadata['blank'] = True

                    # get the measurement
                    self._check_if_file_exists(path, sample)
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")
                    self.update_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: uploaded measurement_type: {measurement_type}, "
                                  f"sample:{sample}, measurements:{set(measures)}, to database")

    def profilometer(self, sample, paths, annealed=True, check_existence=False):
        if self.upload:
            # for converting pathlib paths
            paths = [str(x) for x in paths]
            uploaded = False

            measurement_type = "profilometer"
            measures = []
            for i, path in enumerate(paths):

                uploaded = True
                metadata = dict(blank=False)
                measurement = self._get_position(path)
                metadata['position'] = measurement
                metadata['annealed'] = annealed
                measures.append(measurement)

                if not self._check_if_file_exists(path, sample, check_existence):

                    # get the measurement
                    self._check_if_file_exists(path, sample)
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")
                    self.update_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: uploaded measurement_type: {measurement_type}, "
                                  f"sample:{sample}, measurements:{set(measures)}, to database")

    def conductivity(self, sample, paths, annealed=True, check_existence=False):
        if self.upload:
            # for converting pathlib paths
            paths = [str(x) for x in paths]
            uploaded = False
            # get the measurement
            measurement_type = 'conductivity'
            measures = []
            for i, path in enumerate(paths):

                uploaded = True
                # get the measurement
                measurement = self._get_position(path)
                metadata = dict(position=measurement, annealed=annealed)
                measures.append(measurement)

                if not self._check_if_file_exists(path, sample, check_existence):

                    # attributes are saved so use the file logger
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")

                    self.update_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: uploaded measurement_type: {measurement_type}, "
                                  f"sample:{sample}, measurements:{set(measures)}, to database")

    def images(self, sample, paths, annealed=True, check_existence=False):
        if self.upload:
            uploaded = False
            # get the measurement
            measurement_type = 'image'

            # for converting pathlib paths
            paths = [str(x) for x in paths]

            meta_paths = [x for x in sorted(paths) if ".json" in x]
            image_paths = [x for x in sorted(paths) if ".json" not in x]

            metadata = dict(annealed=annealed)

            measures = []
            for i, path in enumerate(meta_paths):

                if 'processed' in path:
                    measurement_type = 'processed_image'
                else:
                    measurement_type = 'image'

                if not self._check_if_file_exists(path, sample, check_existence):
                    uploaded = True
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=i,
                        tags=["metadata"],
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")
                    self.update_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=i,
                        tags=["metadata"],
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            for i, path in enumerate(image_paths):

                if 'processed' in path:
                    measurement_type = 'processed_image'
                else:
                    measurement_type = 'image'

                if not self._check_if_file_exists(path, sample, check_existence):
                    uploaded = True
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=i,
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                    measures.append(i)
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")
                    self.update_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=i,
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: saving measurement_type: {measurement_type}, "
                                  f"sample:{sample}, measurements:{measures} to database")

    def sensor(self, sample, paths, measurement=None, check_existence=False):
        if self.upload:
            uploaded = False
            for path in paths:
                ctr_index, equip, other, position = hf.file_name_parser(os.path.basename(path))
                measurement_type = other + '_' + equip
                if not self._check_if_file_exists(path, sample, check_existence):
                    uploaded = True
                    self.save_data(
                        sample=sample,
                        measurement_type=measurement_type,
                        measurement=measurement,
                        filepath=str(path))
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")

                    self.update_data(
                        sample=sample,
                        measurement=measurement,
                        measurement_type=measurement_type,
                        filepath=path,
                    )

            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: uploaded measurement_type: {measurement_type}, "
                                  f"sample:{sample} to database")

    def xrf(self, sample, paths, check_existence=False):
        if self.upload:
            uploaded = False

            # for converting pathlib paths
            paths = [str(x) for x in paths]

            image_paths = [x for x in sorted(paths) if ".bmp" in x]
            quantification_paths = [x for x in sorted(paths) if ".json" not in x]

            # images
            measures = []
            for i, path in enumerate(image_paths):
                measurement_type = 'image'
                metadata = dict(brightfield=True)
                # convert to jpg for uploading
                new_path = path.replace(".bmp", ".jpg")
                with open(path, 'rb') as fp:
                    image = Image.open(fp)
                    with open(new_path, 'wb') as op:
                        image.save(op, 'jpeg', quality=95)

                if not self._check_if_file_exists(path, sample, check_existence):
                    uploaded = True
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=i,
                        tags=["image"],
                        measurement_type=measurement_type,
                        filepath=new_path,
                    )
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")

            for i, path in enumerate(quantification_paths):
                measurement_type = 'xrf'
                metadata = dict(quantification_type="weight_percent")
                if not self._check_if_file_exists(path, sample, check_existence):
                    uploaded = True
                    self.save_data(
                        sample=sample,
                        metadata=metadata,
                        measurement=i,
                        tags=["xrf"],
                        measurement_type=measurement_type,
                        filepath=path,
                    )
                    measures.append(i)
                else:
                    self.logger.debug(f"MONGO UPLOADER: File measurement_type: {measurement_type}, "
                                      f"sample:{sample} already EXISTS in database")
            if uploaded:
                self.logger.debug(f"MONGO UPLOADER: saving measurement_type: {measurement_type}, "
                                  f"sample:{sample}, measurements:{measures} to database")

    def _check_if_file_exists(self, filepath, sample, check_existence=False):
        if check_existence:
            campaign_name = os.path.basename(self.campaign_path)

            # get basename without extension
            file_name, file_type = os.path.splitext(os.path.basename(filepath))
            file_type = file_type.split('.')[-1]

            projection = {"_id": 1, "campaign": 1, "sample": 1, 'file_name': 1, 'file_type': 1}

            # connect to database
            try:
                db, collection, fs = self.mongo.connect()
            except:
                self.logger.exception(f"MONGO UPLOADER: Failed to connect to the database")
                return True

            query = {'$and': [{"campaign": campaign_name}, {"sample": sample},
                              {"file_name": file_name}, {"file_type": file_type}]}
            result = collection.find_one(query, projection=projection)

            if result:
                return True
            else:
                return False
        else:
            return False

    def _get_position(self, path):
        try:
            measurement = int(re.search(".*pos_(?P<pos>[0-9]+)", path).group('pos'))
            return measurement
        except AttributeError:
            self.logger.error(f"MONGO UPLOADER: failed to identify the position in: {path}")
            return None

    def _get_folder_path(self, name_format: str, index: int):
        folder_name = name_format.format(index)
        folder_path = None
        for folder in os.listdir(self.campaign_path):
            if folder == folder_name:
                folder_path = os.path.join(self.campaign_path, folder)
                break

        if folder_path is None:
            raise ValueError(f'MONGO UPLOADER: Could not find specified sample folder - {folder_name}')

        return folder_path

    def _get_data_paths(self, sample: int, complete_sample: dict) -> dict:
        data = {}

        sample_path = self._get_folder_path(name_format='sample_{0:03d}', index=sample)
        tree = hf.tree(sample_path)

        campaign_target_files = complete_sample.get(self.robot, {})

        for typ in campaign_target_files.keys():

            ls = campaign_target_files[typ]

            if typ == 'position_identifier':
                continue

            paths = []
            for identifier in ls:

                files = tree.find_file(name=identifier)

                if not files:
                    self.logger.info(f'MONGO UPLOADER: Could not find "{identifier}" in the folder.\n '
                                     f'Dataset for sample {sample} is NOT COMPLETE\n'
                                     f'Returning empty dataset')

                paths += files
            paths.sort()
            data[typ] = paths

        return data

    def upload_sample(self, sample, complete_sample=None, check_existence=True):
        try:
            if not complete_sample:
                self.logger.info(f'MONGO UPLOADER: Using default complete sample\n\n {COMPLETE_SAMPLE}')
                complete_sample = COMPLETE_SAMPLE

            data = self._get_data_paths(sample, complete_sample)

            for k, v in data.items():
                function = self.__getattribute__(k)
                function(sample=sample, paths=v, check_existence=check_existence)
        except:
            self.logger.exception(f"MONGO UPLOADER: Failed to upload to the database")

    def upload_campaign(self, complete_sample=COMPLETE_SAMPLE):
        samples = [int(f.split('_')[1]) for f in os.listdir(self.campaign_path) if 'sample_' in f]
        samples.sort()

        for sample in samples:
            self.upload_sample(sample=sample, complete_sample=complete_sample)
        pass


if __name__ == '__main__':
    logging.basicConfig(level=logging.DEBUG)
    campaign = r'W:\data\testing\2021-05-31_14-20-42-testing2'
    robot = 'zippleback'
    experiment = 'combustion_synthesis_30072020'
    upload = True
    sample = 0

    port = "27017"

    mongo = AdaMongo(
        # address="206.12.90.248",
        address="137.82.65.61",
        port=port,
        **{"username": 'ada_admin',
           "password": 'Unicorn112!',
           "database_name": 'ada_database',
           "collection_name": 'ada'}
    )

    mongo_upload = MongoUpload(upload=upload,
                               mongo=mongo,
                               campaign_path=campaign,
                               robot=robot,
                               experiment=experiment)

    # mongo_upload.xrf()

    mongo_upload.upload_campaign()

    # mongo_upload.upload_sample(sample=0)

    # mongo_upload.update_data(
    #     sample=0,
    #     measurement=None,
    #     measurement_type='sample_parameters',
    #     filepath=r"W:\data\experiments\2021-05-31_14-20-42\sample_000",
    # )
