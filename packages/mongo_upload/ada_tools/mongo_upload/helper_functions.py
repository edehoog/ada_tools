import os
import logging

logger = logging.getLogger(__name__)


class Node:
    def __init__(self,
                 ntype: str,
                 name: str,
                 path: str):
        self.type = ntype
        self.name = name
        self.path = path
        self.children = []

    def add_child(self,
                  node):
        self.children.append(node)

    def to_dict(self):
        dictionary = dict()

        if self.children:
            children = [child.to_dict() for child in self.children]
            dictionary['children'] = children
        else:
            pass
        dictionary['path'] = self.path
        dictionary['ntype'] = self.type
        dictionary['name'] = self.name

        return dictionary

    def find_file(self, name):
        list_of_files = []
        if compare(test=self.name, template=name):
            list_of_files.append(self.path)
            return list_of_files
        else:
            for child in self.children:
                list_of_files += child.find_file(name)
            return list_of_files

    @classmethod
    def from_dict(cls, dictionary):
        obj = cls(ntype='',
                  name='',
                  path='')

        obj.__dict__.update(dictionary)

        if obj.children:
            obj.children = [Node.from_dict(child) for child in obj.children]

        return obj


def tree(dir):
    nroot = Node(ntype='folder',
                name=os.path.basename(dir),
                path=dir)
    for root, dirs, files in os.walk(dir):
        dirs.sort()
        files.sort()
        for file in files:
            child = Node(ntype='file',
                         name=file,
                         path=os.path.join(root, file))
            nroot.add_child(child)
        for d in dirs:
            child = tree(os.path.join(root, d))
            nroot.add_child(child)

        return nroot


def compare(test: str, template: str):
    if len(test) != len(template):
        return False
    elif '*' in template:
        for num, char in enumerate(template):
            if char == '*':
                continue
            else:
                if char != test[num]:
                    return False
    else:
        return test == template
    return True


def file_name_parser(filename: str):
    name, extension = os.path.splitext(os.path.basename(filename))

    # if filename with no extension was passed
    try:
        extension = extension.split('.')[1]
    except IndexError:
        extension = None

    # the current filename standard is <control_index>-<equipment>-<other_notes>-<pos_N>
    # the file name should always have control_index and equipment
    array = name.split('-')
    if len(array) == 3 and 'pos' in array[-1]:
        ctrl_ix = array[0]
        equip = array[1]
        other = None
        position = array[2].split('_')[-1]
    elif len(array) == 3:
        ctrl_ix = array[0]
        equip = array[1]
        other = array[2]
        position = None
    elif len(array) == 4:
        ctrl_ix = array[0]
        equip = array[1]
        other = array[2]
        position = array[3].split('_')[-1]
    else:
        raise ValueError(f'Error parsing the filename {filename}')

    return ctrl_ix, equip, other, position

if __name__ == '__main__':

    t = tree('/Users/alexproskurin/zb-data/2020-03-24_18-51-00/sample_001')

    template = '***-uvvis-_r-pos_*.csv'
    test = '009-uvvis-_r-pos_6.csv'

    files = t.find_file(template)

    print(files)
