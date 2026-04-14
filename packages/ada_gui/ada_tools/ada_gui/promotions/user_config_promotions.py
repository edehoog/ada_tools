from PyQt5 import QtCore, QtGui, QtWidgets


class ActionList(QtWidgets.QListWidget):
    keyPressed = QtCore.pyqtSignal(int)

    def keyPressEvent(self, event):
        super(ActionList, self).keyPressEvent(event)
        self.keyPressed.emit(event.key())

    def delete(self, keypressed):
        if keypressed == QtCore.Qt.Key_Delete:
            row = self.currentRow()
            self.takeItem(row)


class ViewTree(QtWidgets.QTreeWidget):
    def __init__(self, item):
        super().__init__()

    def fill_item(self, item, value, global_editable=False):
        def new_item(parent, text, val=None, editable=False, type=None):
            child = QtWidgets.QTreeWidgetItem([text])
            self.fill_item(child, val, global_editable=global_editable)
            if type is not None:
                child.setText(1, type)
            parent.addChild(child)
            child.setExpanded(True)
            if editable:
                child.setFlags(QtCore.Qt.ItemIsEditable | QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable)

        if value is None:
            return
        elif isinstance(value, dict):
            for key, val in sorted(value.items()):
                new_item(item, str(key), val, type=str(type(value)))
        # elif isinstance(value, (list, tuple)):
        #     for val in value:
        #         text = (str(val) if not isinstance(val, (dict, list, tuple))
        #                 else '[%s]' % type(val).__name__)
        #         new_item(item, text, val)
        else:
            new_item(item, str(value), editable=global_editable, type=str(type(value)))

    def return_top_parent(self, item):
        parent = item.parent()
        if parent is not None:
            return self.return_top_parent(parent)
        else:
            return item

    def return_tree_as_list(self):
        ret_list = []
        for i in range(0, self.topLevelItemCount()):
            top_item = self.topLevelItem(i)
            label = top_item.text(0)

            if top_item.child(0).text(1) == "<class 'dict'>":
                ret_list.append(f'\t"{label}": {{\n')
            else:
                ret_list.append(f'\t"{label}": ')
            for j in range(top_item.childCount()):
                ret_list += self.walk(top_item.child(j), 1)
            ret_list.append('\t}\n')
        return ret_list

    def walk(self, tree, level):
        label = tree.text(0)
        type = tree.text(1)
        ret_list = []
        tab_str = ''
        for i in range(0, level + 1):
            tab_str += '\t'
        if tree.childCount() > 0:
            if tree.child(0).text(1) == "<class 'dict'>":
                ret_list.append(f'{tab_str}"{label}": {{\n')
            else:
                ret_list.append(f'{tab_str}"{label}": ')
            for j in range(tree.childCount()):
                ret_list += self.walk(tree.child(j), level + 1)
            if tree.child(0).text(1) == "<class 'dict'>" or tree.childCount() > 1:
                ret_list.append(f'{tab_str}}},\n')
        elif type == "<class 'str'>":
            ret_list.append(f'r"{label}",\n')
        else:
            ret_list.append(f'{label},\n')

        return ret_list

    def return_branch(self, item, returned_item):
        parent = item.parent()
        if returned_item is not None:
            new_item = QtWidgets.QTreeWidgetItem()
            new_item.setText(0, item.text(0))
            new_item.setText(1, item.text(1))
            new_item.addChild(returned_item)
        else:
            new_item = item.clone()
        if parent is None:
            return new_item
        else:
            return self.return_branch(parent, new_item)

    def graft_branch_to_branch(self, dest_branch, source_branch):
        found = False
        for i in range(0, dest_branch.childCount()):
            top_item = dest_branch.child(i)
            if top_item.text(1) != "<class 'dict'>":
                dest_branch.removeChild(top_item)
                continue
            if top_item.text(0) == source_branch.text(0):
                found = True
                if source_branch.childCount() > 0:
                    for j in range(0, source_branch.childCount()):
                        self.graft_branch_to_branch(dest_branch=top_item, source_branch=source_branch.child(j))
                else:
                    return
        if not found:
            new_item = source_branch.clone()
            dest_branch.insertChild(dest_branch.childCount(), new_item)
            dest_branch.setExpanded(True)

    def graft_branch_to_tree(self, tree, branch):
        found = False
        for i in range(0, tree.topLevelItemCount()):
            top_item = tree.topLevelItem(i)
            if top_item.text(0) == branch.text(0):
                found = True
                if branch.childCount() > 0:
                    for j in range(0, branch.childCount()):
                        self.graft_branch_to_branch(dest_branch=top_item, source_branch=branch.child(j))
                else:
                    return
        if not found:
            tree.insertTopLevelItem(tree.topLevelItemCount(), branch)

    def remove_item(self):
        item = self.currentItem()
        if item is None:
            return
        if item.parent() is None:
            self.takeTopLevelItem(self.indexOfTopLevelItem(item))
        else:
            item.parent().removeChild(item)

    def set_children_editable(self):
        it = QtWidgets.QTreeWidgetItemIterator(self)
        item = it.value()
        while item:
            if item.childCount() == 0:
                item.setFlags(QtCore.Qt.ItemIsEditable | QtCore.Qt.ItemIsEnabled | QtCore.Qt.ItemIsSelectable)
            it += 1
            item = it.value()

